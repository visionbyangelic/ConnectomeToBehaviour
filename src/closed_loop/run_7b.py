"""Part 7b runner: the walk/halt run set under the frozen preregistration.

Runs in the BODY environment (FlyGym 2.1.1 / MuJoCo 3.16.0 / numpy
2.5.5) and spawns brain_worker_7b.py in the brain environment; the two
speak the JSON-lines contract in src/first_loop/protocol.py. One
episode (preregistration sections 2, 5, 5.1, 5.2, 5.3, 12 item 9):

  arena    -- the Part 7b arena (src/closed_loop/arena_7b.py): the
              NeuroMechFly legs-only body on flat ground, spawn
              (0, 0, 0.8), food disc radius 2.0 mm, centre 30 mm ahead,
              controller reset to the tripod starting phases before
              every run through the one shared helper.
  settle   -- Part 4 section 2.3, unchanged: zero-command chunks until
              three consecutive chunks each show at most 2 leg-contact
              transitions and at most 0.01 mm thorax-height change; cap
              30 chunks. An episode that does not settle is INVALID in
              its manifest, counts as a failed episode, and is never
              replaced, extended or re-run under the same episode ID.
              Settle uses no brain input of any kind.
  chunk k  -- 1. BRAIN: the worker runs the frozen brain for one 100 ms
                 chunk with the JON and sugar drives as this chunk's
                 drive state dictates, and returns the readout counts.
              2. DECODE: the frozen toy decoder turns the pooled aDN1
                 plus aDN2-left count into the symmetric 2-vector.
              3. BODY: the body steps 100 ms under that signal. The
                 food-contact event is tracked per physics step
                 (debounce: ON after 10 consecutive steps with
                 front-tarsus to food force above 0, OFF after 50
                 consecutive steps without), and the leg-contact
                 transitions in this body chunk set the JON drive for
                 the NEXT brain chunk in the closed-loop modes: exactly
                 one chunk of feedback latency.

Drive state per mode (section 5):
  arm (a) closed -- scripted touch pulse, JON ON chunks 2-3; from chunk
      4 the JON drive follows section 2.1 from the body's own
      transitions (ON at 8 or more transitions in a chunk, OFF at 2 or
      fewer, hold between); sugar gated on the food-contact event.
  arm (b) replay -- the full sensory drive of arm (a) episode pi(s)
      under the derangement (section 5): both the JON ON/OFF schedule
      and the sugar-gate schedule replayed as a scripted schedule, the
      feedback wire cut (transitions logged, never converted). Arm (b)'s
      own food contact is measured but does not determine its sensory
      input. The pulse is part of the replayed schedule.
  arm (c) no-drive -- no JON drive in any chunk, no pulse. The sugar
      gate is armed and logged (the event logic runs; sugar follows the
      event), and the chain runs on the real, undriven aDN silence.
  intervention -- arm (a)'s closed-loop configuration with the lesion
      applied to the brain from before t = 0 (INT: no lesion; L-aDN:
      block_output on aDN1 + aDN2-left; C-aDN-1 to 5: block_output on
      the frozen matched-control sets from matched_controls_7b.json).

Run order (section 5.2): arm (a) first 5 episodes (seeds 8000-8004)
for the anchor check (section 8.1), then arm (a) 8005-8019, then arm
(b), then arm (c), then the intervention configurations. The anchor
must pass before anything after it runs. The INVALID rule (section 5)
is applied from the completed arm (a) results: an INVALID arm (a)
episode's arm (c) partner is also INVALID and arm (b) episode s-1
loses its schedule (wraparound: a_8000 INVALID removes b_8019), with
no substitution; a settle failure identical at every seed voids the
whole run set.

Run records (section 12 item 9): every episode writes a directory
holding manifest.json, body_log.jsonl, brain_log.jsonl, summary.json,
brain_worker.log and train.npz. The manifest carries the frozen
brain-model commit/tag and this freeze's commit/tag, the declared
drives, seeds, configuration, arm, lesion set where applicable,
envelope labels, data hashes for every input artefact, and the git
state. The runner refuses a non-empty episode directory. A crashed or
partial attempt voids the run: the attempt is moved aside under
<root>/void/ and the re-run takes a new run_id. No partial episode
set is ever analysed. Every run report states its invalid-episode
count and rate.

Body rows carry the fields the analysis script needs (analysis_7b.py):
chunk, thorax_xyz_mm, food_contact_at_chunk_end, thorax_heading_rad
(and thorax_quat), leg_contact_flags in leg order L1, R1, L2, R2, L3,
R3, contact_transitions, travel_mm. The leg flags are the sim's
ground-contact flags reordered from the sim's leg order
(lf, lm, lh, rf, rm, rh) into the analysis order. Thorax heading is
the yaw of the thorax's local +x axis in world coordinates, computed
from the thorax quaternion exactly as analysis_7b._heading_from_quat
does. Post-switch-off counts are monitored in every closed-loop
episode as a free out-of-sample check on the section 3 allowances
(JON allowed only on the switch-off step, aDN only inside the first
20 ms of a switch-off chunk), from the saved spike table.

Usage (body env):
  run_7b.py --mode episode --arm a --seed 8000 --out DIR
  run_7b.py --mode episode --arm b --seed 8000 --replay-source DIR --out DIR
  run_7b.py --mode episode --arm c --seed 8000 --out DIR
  run_7b.py --mode episode --config INT --seed 8100 --out DIR
  run_7b.py --mode episode --config L-aDN --seed 8100 --out DIR
  run_7b.py --mode anchor --root results/closed_loop/part7b
  run_7b.py --mode run-set --root results/closed_loop/part7b
"""

import argparse
import csv
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]                       # repo/src/closed_loop -> repo
WORKSPACE = REPO.parent                      # connectome-work/
BRAIN_PYTHON = WORKSPACE / "envs" / "brain" / "bin" / "python"
WORKER = HERE / "brain_worker_7b.py"
# src/first_loop FIRST: both src/first_loop and src/closed_loop hold a
# module named protocol, and this runner speaks the first_loop
# contract (the brain worker's). The closed_loop protocol is the Part
# 5 feeding one and must not shadow it. Each insert(0) puts its path
# at the front, so the inserts run in reverse priority order and
# first_loop ends up first.
sys.path.insert(0, str(REPO / "src" / "closed_loop"))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "src" / "first_loop"))

import protocol  # noqa: E402
from decoder import ToyDecoder  # noqa: E402
from sensory import ContactTransitions  # noqa: E402

from flygym_demo.complex_terrain import (  # noqa: E402
    HybridControllerObservation, HybridTurningController,
    apply_locomotion_action)

from arena_7b import (FLY_NAME, build_7b_arena, food_forces,  # noqa: E402
                      front_tarsus_geom_ids, make_7b_controller)

import analysis_7b  # noqa: E402

import mujoco as mj  # noqa: E402

# Frozen values (preregistration sections 2, 5, 7, 12 item 9).
N_CHUNKS = 100
CHUNK_MS = 100
PULSE_CHUNKS = (2, 3)
SUGAR_RATE_HZ = 200.0
JON_RATE_HZ = 150.0
JON_ON = 8
JON_OFF = 2
ON_STEPS = 10
OFF_STEPS = 50
ARM_SEEDS = tuple(range(8000, 8020))
INTERVENTION_SEEDS = tuple(range(8100, 8120))
CONFIGS = ("INT", "L-aDN", "C-aDN-1", "C-aDN-2", "C-aDN-3",
           "C-aDN-4", "C-aDN-5")
FREEZE_COMMIT = "e1f40462a68cfd2f87325ec0fc4e519bf667db09"
FREEZE_TAG = "part3-prereg-v2"
PART7B_COMMIT = "cd21efbe6c7a46589fd3ca70c40ae04657b67fa9"
PART7B_TAG = "part7b-prereg-v1"
# Student-t 95% critical value at 4 degrees of freedom, for the anchor
# mean's descriptive CI over its 5 episodes (section 8.1 non-gating
# report; not a registered confirmatory interval).
T_CRIT_DF4 = 2.776
# Sim leg order from fly.get_legs_order(); analysis order is
# L1, R1, L2, R2, L3, R3. LEG_PERM[k] is the sim index of the k-th
# analysis-order leg: lf, rf, lm, rm, lh, rh.
LEG_PERM = (0, 3, 1, 4, 2, 5)


def file_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def code_hashes():
    return {"run_7b.py": file_sha256(HERE / "run_7b.py"),
            "brain_worker_7b.py": file_sha256(WORKER)}


def git_state():
    """Section 12 item 9 evidence: HEAD, tags at HEAD, tree status.
    `tracked_clean` says whether the TRACKED tree is clean; the full
    porcelain (including untracked run artefacts under results/, which
    are expected) is recorded as `status_porcelain`, never tidied
    away."""
    def git(*args):
        return subprocess.run(["git", "-C", str(REPO), *args],
                              capture_output=True, text=True,
                              check=True).stdout.strip()
    porcelain = git("status", "--porcelain")
    tracked = git("status", "--porcelain", "--untracked-files=no")
    return {"head": git("rev-parse", "HEAD"),
            "tags_at_head": git("tag", "--points-at", "HEAD").split(),
            "status_porcelain": porcelain,
            "working_tree_dirty": bool(porcelain),
            "tracked_clean": tracked == ""}


def heading_from_quat(q):
    """Thorax heading in radians, exactly as analysis_7b does it: the
    yaw of the thorax's local +x axis in world coordinates."""
    w, x, y, z = (float(v) for v in q)
    return math.atan2(2.0 * (w * z + x * y),
                      1.0 - 2.0 * (y * y + z * z))


def load_control_sets():
    """The frozen matched-control sets (section 5.4), in order:
    C-aDN-1 is control_sets[0], and so on. No re-selection here."""
    data = json.loads(
        (HERE / "matched_controls_7b.json").read_text())
    out = {}
    for i, entry in enumerate(data["control_sets"]):
        name = f"C-aDN-{i + 1}"
        out[name] = {"sub_seed": entry["sub_seed"],
                     "member_flywire_ids":
                         [int(v) for v in entry["member_flywire_ids"]]}
    return out


class BrainLink:
    """The driver side of the bridge contract: owns the worker process."""

    def __init__(self, seed, out_dir, lesion_id, lesion_flywire_ids):
        self.worker_log = open(out_dir / "brain_worker.log", "w")
        self.proc = subprocess.Popen(
            [str(BRAIN_PYTHON), str(WORKER)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=self.worker_log, text=True, bufsize=1)
        start = protocol.make_start(seed, SUGAR_RATE_HZ, JON_RATE_HZ)
        start["train_out"] = str(out_dir / "train.npz")
        start["lesion_id"] = lesion_id
        start["lesion_flywire_ids"] = lesion_flywire_ids
        self._send(start)
        reply = self._read()
        if reply.get("type") != "ready":
            raise RuntimeError(f"worker did not become ready: {reply!r}")
        self.ready = reply

    def _send(self, message):
        self.proc.stdin.write(protocol.dumps_line(message))
        self.proc.stdin.flush()

    def _read(self):
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("brain worker closed its output "
                               "(see the worker log)")
        return protocol.loads_line(line)

    def chunk(self, chunk, jon_on, sugar_on):
        msg = protocol.make_chunk(chunk, CHUNK_MS, jon_on)
        msg["sugar_on"] = bool(sugar_on)
        self._send(msg)
        return protocol.validate_counts_reply(self._read(), chunk)

    def close(self):
        try:
            self._send(protocol.make_end())
            reply = self._read()
            if reply.get("type") != "bye":
                raise RuntimeError(f"worker did not say bye: {reply!r}")
        finally:
            self.proc.wait(timeout=120)
            self.worker_log.close()
        return reply


def read_replay_schedule(source_dir, n_chunks):
    """Arm (b) replay schedule (section 5): the JON and sugar-gate
    schedules of the source arm (a) episode, as sent to its brain,
    read from the source episode's body log. Returns the two per-chunk
    lists and the schedule's hash."""
    rows = [json.loads(ln) for ln in
            (Path(source_dir) / "body_log.jsonl").read_text().splitlines()
            if ln.strip()]
    rows.sort(key=lambda r: r["chunk"])
    if len(rows) != n_chunks:
        raise ValueError(f"replay source {source_dir} holds "
                         f"{len(rows)} chunks, expected {n_chunks}")
    jon = [bool(r["jon_on"]) for r in rows]
    sugar = [bool(r["sugar_on"]) for r in rows]
    digest = hashlib.sha256(
        json.dumps({"jon_on": jon, "sugar_on": sugar},
                   sort_keys=True).encode()).hexdigest()
    return jon, sugar, digest


def _id_set(name):
    """FlyWire IDs of one neuron-set population, read from the frozen
    artefact (never re-typed). Used only by the post-switch-off
    monitor, which classifies spikes from the saved spike table."""
    path = REPO / "data" / "neuron_sets" / f"{name}.csv"
    with open(path, newline="") as fh:
        return {int(row["flywire_id"]) for row in csv.DictReader(fh)}


def post_switch_off_monitor(train_path, jon_sent):
    """Section 5: post-switch-off counts in a closed-loop episode, as
    a free out-of-sample check on the section 3 allowances. For every
    chunk where the JON drive switches off (ON in chunk k, OFF in
    chunk k+1), count the JON and pooled-aDN spikes in the 200-step
    (20 ms) window starting at the switch-off step, the first timestep
    of chunk k+1, and the spikes on that step itself. Returns the list
    of switch-offs; an empty list when the drive never switches off.
    A monitor, not a gate: no pass or fail is attached."""
    z = np.load(train_path)
    root_ids = np.asarray(z["root_ids"])
    times = np.asarray(z["times_s"])
    jon_ids = _id_set("jon_all")
    adn_ids = _id_set("adn1") | _id_set("adn2_left")
    jon_mask = np.isin(root_ids, list(jon_ids))
    adn_mask = np.isin(root_ids, list(adn_ids))
    jon_times = times[jon_mask]
    adn_times = times[adn_mask]
    out = []
    for k in range(len(jon_sent) - 1):
        if jon_sent[k] and not jon_sent[k + 1]:
            t0 = (k + 1) * 0.1
            step_end = t0 + 0.0001
            win_end = t0 + 0.02
            jon_step = int(((jon_times >= t0)
                            & (jon_times < step_end)).sum())
            jon_win = int(((jon_times >= t0)
                           & (jon_times < win_end)).sum())
            adn_step = int(((adn_times >= t0)
                            & (adn_times < step_end)).sum())
            adn_win = int(((adn_times >= t0)
                           & (adn_times < win_end)).sum())
            adn_steps = [round(float(t), 4) for t in
                         adn_times[(adn_times >= t0)
                                   & (adn_times < win_end)]]
            out.append({"switch_off_chunk": k + 1,
                        "switch_off_step_s": t0,
                        "jon_spikes_on_switch_off_step": jon_step,
                        "jon_spikes_in_20ms_window": jon_win,
                        "adn_spikes_on_switch_off_step": adn_step,
                        "adn_spikes_in_20ms_window": adn_win,
                        "adn_spike_times_in_window_s": adn_steps})
    return out


def run_episode(unit):
    """Run one episode. unit carries: kind ("arm" or "config"), arm
    ("a", "b" or "c") or config ("INT", "L-aDN", "C-aDN-1" ...), seed,
    out_dir, run_id, attempt, n_chunks, replay_source (arm b only).
    Refuses a non-empty output directory. Returns the summary."""
    out_dir = Path(unit["out_dir"])
    if out_dir.exists() and any(out_dir.iterdir()):
        raise RuntimeError(f"refusing non-empty run directory {out_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)
    wall0 = time.time()
    seed = int(unit["seed"])
    n_chunks = int(unit.get("n_chunks", N_CHUNKS))
    arm = unit.get("arm")
    config = unit.get("config")
    mode = {"a": "closed", "b": "replay", "c": "nodrive"}.get(arm,
                                                             "closed")
    # Lesion (intervention only): the worker resolves L-aDN by name;
    # the control sets come from the frozen artefact.
    lesion_id = None
    lesion_flywire_ids = []
    if config == "L-aDN":
        lesion_id = "L-aDN"
        lesion_flywire_ids = "L-aDN"
    elif config is not None and config.startswith("C-aDN-"):
        lesion_id = config
        lesion_flywire_ids = load_control_sets()[config][
            "member_flywire_ids"]
    replay_jon = replay_sugar = None
    replay_digest = None
    if mode == "replay":
        replay_jon, replay_sugar, replay_digest = read_replay_schedule(
            unit["replay_source"], n_chunks)

    fly, world, sim, arena = build_7b_arena()
    m = sim.mj_model
    food_gid = mj.mj_name2id(m, mj.mjtObj.mjOBJ_GEOM, "food")
    tarsus_gids = front_tarsus_geom_ids(sim)
    thorax_idx = [s.name for s in fly.get_bodysegs_order()].index(
        "c_thorax")
    controller = make_7b_controller(sim)
    steps_per_chunk = int(round(0.1 / sim.timestep))

    def contact_flags():
        contact, *_ = sim.get_ground_contact_info(FLY_NAME)
        flags = [bool(f) for f in np.asarray(contact).reshape(-1)]
        if len(flags) != 6:
            raise RuntimeError(f"expected 6 leg contact flags, got "
                               f"{len(flags)}")
        # Sim order (lf, lm, lh, rf, rm, rh) into analysis order
        # (L1, R1, L2, R2, L3, R3).
        return [flags[i] for i in LEG_PERM]

    def thorax_xyz():
        return np.asarray(sim.get_body_positions(FLY_NAME)[thorax_idx],
                          dtype=float)

    def thorax_quat():
        return np.asarray(
            sim.get_body_rotations(FLY_NAME)[thorax_idx], dtype=float)

    transitions = ContactTransitions(n_legs=6)
    transitions.set_baseline(contact_flags())

    def zero_chunk():
        n_trans = 0
        heights = []
        for _ in range(steps_per_chunk):
            obs = HybridControllerObservation.from_sim(sim, FLY_NAME)
            action = controller.step(np.array([0.0, 0.0]), obs)
            apply_locomotion_action(sim, FLY_NAME, action)
            sim.step()
            n_trans += transitions.update(contact_flags())
            heights.append(float(thorax_xyz()[2]))
        heights = np.array(heights)
        return n_trans, float(heights.max() - heights.min())

    # Settle per Part 4 section 2.3, zero command, no brain input.
    settle_chunks = []
    good_streak = 0
    settled = False
    for c in range(30):
        n_trans, dh = zero_chunk()
        ok = n_trans <= 2 and dh <= 0.01
        settle_chunks.append({"chunk": c, "transitions": n_trans,
                              "thorax_dh_mm": dh, "ok": bool(ok)})
        good_streak = good_streak + 1 if ok else 0
        if good_streak >= 3:
            settled = True
            break
    link = BrainLink(seed, out_dir, lesion_id, lesion_flywire_ids)
    decoder = ToyDecoder()
    body_records = []
    brain_records = []
    jon_on = False
    event_on = False
    on_streak = 0
    off_streak = 0
    prev_xy = thorax_xyz()[:2]
    validity = "VALID" if settled else "INVALID"
    try:
        if settled:
            for k in range(n_chunks):
                if mode == "closed":
                    pulse = k in PULSE_CHUNKS
                    jon = pulse or jon_on
                    jon_source = ("pulse" if pulse else
                                  "feedback" if jon else "off")
                    sugar_sent = event_on
                elif mode == "replay":
                    jon = replay_jon[k]
                    jon_source = ("replay" if jon else "replay-off")
                    sugar_sent = replay_sugar[k]
                else:  # nodrive: no JON in any chunk, no pulse
                    jon = False
                    jon_source = "off"
                    sugar_sent = event_on
                reply = link.chunk(k, jon, sugar_sent)
                counts = reply
                dn_count = counts["adn1"] + counts["adn2_left"]
                amplitude, rate_inst, rate_ema = decoder.update(
                    dn_count, 0.1)
                sig = np.array([amplitude, amplitude])
                chunk_transitions = 0
                max_tf = 0.0
                max_labrum = 0.0
                for _ in range(steps_per_chunk):
                    obs = HybridControllerObservation.from_sim(
                        sim, FLY_NAME)
                    action = controller.step(sig, obs)
                    apply_locomotion_action(sim, FLY_NAME, action)
                    sim.step()
                    chunk_transitions += transitions.update(
                        contact_flags())
                    labrum_f, tf = food_forces(sim, food_gid,
                                               tarsus_gids)
                    max_tf = max(max_tf, tf)
                    max_labrum = max(max_labrum, labrum_f)
                    if tf > 0:
                        on_streak += 1
                        off_streak = 0
                        if on_streak >= ON_STEPS and not event_on:
                            event_on = True
                    else:
                        off_streak += 1
                        on_streak = 0
                        if off_streak >= OFF_STEPS and event_on:
                            event_on = False
                pos = thorax_xyz()
                quat = thorax_quat()
                travel = float(np.linalg.norm(pos[:2] - prev_xy))
                prev_xy = pos[:2]
                flags = contact_flags()
                if mode == "closed" and chunk_transitions >= JON_ON:
                    jon_on = True
                elif mode == "closed" and chunk_transitions <= JON_OFF:
                    jon_on = False
                body_records.append({
                    "chunk": k, "jon_on": bool(jon),
                    "jon_source": jon_source,
                    "sugar_on": bool(sugar_sent),
                    "food_contact_at_chunk_end": bool(event_on),
                    "food_event_at_chunk_end": bool(event_on),
                    "max_front_tarsus_food_force_N": max_tf,
                    "max_labrum_food_force_N": max_labrum,
                    "thorax_xyz_mm": [float(v) for v in pos],
                    "thorax_z_mm": float(pos[2]),
                    "thorax_heading_rad": heading_from_quat(quat),
                    "thorax_quat": [float(v) for v in quat],
                    "leg_contact_flags": flags,
                    "contact_transitions": chunk_transitions,
                    "travel_mm": travel,
                })
                brain_records.append({
                    "chunk": k, "counts": counts,
                    "t0_s": k * 0.1, "t1_s": (k + 1) * 0.1,
                    "jon_on": bool(jon), "sugar_on": bool(sugar_sent),
                    "dn_count": dn_count,
                    "dn_rate_inst_hz": rate_inst,
                    "dn_rate_ema_hz": rate_ema,
                    "amplitude": amplitude,
                })
    finally:
        bye = link.close()
        sim.close()
    wall = round(time.time() - wall0, 1)

    def rehash_train():
        z = np.load(out_dir / "train.npz")
        return hashlib.sha256(
            np.asarray(z["root_ids"]).tobytes()
            + np.asarray(z["times_s"]).tobytes()).hexdigest()

    train_sha = rehash_train()
    if train_sha != bye.get("spike_table_sha256"):
        raise RuntimeError(
            f"spike table rehash {train_sha} does not match the "
            f"worker hash {bye.get('spike_table_sha256')}")
    jon_sent = [r["jon_on"] for r in body_records]
    monitor = None
    monitor_note = None
    if mode == "closed" and body_records:
        monitor = post_switch_off_monitor(out_dir / "train.npz",
                                          jon_sent)
    elif mode == "closed":
        monitor = []
    else:
        monitor_note = ("not an arm (a) closed-loop episode: the "
                        "section 5 monitor runs on arm (a) episodes "
                        "only")
    travels = [r["travel_mm"] for r in body_records]
    travel_10_19 = (float(np.mean(travels[10:20]))
                    if len(travels) >= 20 else None)
    events = [r["food_contact_at_chunk_end"] for r in body_records]
    summary = {
        "completed": True,
        "completed_chunks": len(body_records),
        "episode_validity": validity,
        "invalid_reason": (None if settled else
                           "settle failed: no three consecutive "
                           "zero-command chunks within the cap of 30 "
                           "met the Part 4 section 2.3 criteria"),
        "first_contact_chunk": next(
            (k for k, v in enumerate(events) if v), None),
        "event_on_chunks": int(sum(events)),
        "max_front_tarsus_food_force_N": max(
            (r["max_front_tarsus_food_force_N"] for r in body_records),
            default=None),
        "total_travel_mm": float(sum(travels)),
        "mean_travel_10_19_mm": travel_10_19,
        "walking": bool(travel_10_19 is not None
                        and travel_10_19 > 0.5),
        "spike_table_sha256": train_sha,
        "n_spikes": bye.get("spikes"),
        "post_switch_off_monitor": monitor,
        "post_switch_off_monitor_note": monitor_note,
        "wall_clock_s": wall,
        "run_id": unit["run_id"],
        "attempt": unit["attempt"],
    }
    manifest = {
        "part": "7b",
        "run_kind": unit.get("run_kind", "episode"),
        "arm": arm,
        "configuration": config,
        "mode": mode,
        "seed": seed,
        "run_id": unit["run_id"],
        "attempt": unit["attempt"],
        "n_chunks": n_chunks,
        "scenario": {
            "drives": [
                {"name": "jon", "populations": ["jon_all"],
                 "rate_hz": JON_RATE_HZ,
                 "mode": ("feedback" if mode == "closed" else
                          "replay" if mode == "replay" else "off"),
                 "envelope": "CONSTRUCTED AND ARBITRARY, OUTSIDE "
                             "THE VALIDATED ENVELOPE"},
                {"name": "sugar", "populations": ["sugar_grn_right"],
                 "rate_hz": SUGAR_RATE_HZ,
                 "mode": ("event-gated" if mode in ("closed", "nodrive")
                          else "replay"),
                 "envelope": "constructed sensory signal, OUTSIDE "
                             "THE VALIDATED ENVELOPE"},
            ],
            "pulse_chunks": list(PULSE_CHUNKS) if mode == "closed"
                          else [],
            "jon_rule": ("ON at 8 or more transitions, OFF at 2 or "
                         "fewer, hold between; pulse chunks 2-3"
                         if mode == "closed" else
                         "replay of the source schedule"
                         if mode == "replay" else
                         "no JON drive in any chunk"),
            "decoder": "frozen toy decoder (decoder.py): pooled "
                       "aDN1+aDN2-left rate, EMA tau=0.2 s, ramp "
                       "2->40 Hz",
            "arena": ("NeuroMechFly legs-only, flat ground, spawn "
                      "(0, 0, 0.8), food disc radius 2.0 mm, centre "
                      "30 mm ahead; controller reset to tripod "
                      "starting phases before every run "
                      "(src/closed_loop/arena_7b.py)"),
        },
        "lesion": (None if lesion_id is None else {
            "id": lesion_id,
            "flywire_ids": link.ready.get("lesion_flywire_ids"),
            "n_outgoing_weights_zeroed":
                link.ready.get("n_outgoing_weights_zeroed")}),
        "replay_source": (None if mode != "replay" else {
            "arm_a_episode_dir": str(unit["replay_source"]),
            "arm_a_seed": analysis_7b.derangement(seed),
            "schedule_sha256": replay_digest}),
        "ctb_freeze": {"expected_commit": FREEZE_COMMIT,
                       "expected_tag": FREEZE_TAG},
        "part7b_freeze": {"commit": PART7B_COMMIT,
                          "tag": PART7B_TAG},
        "git": git_state(),
        "code_hashes": code_hashes(),
        "data_hashes": link.ready.get("data_hashes"),
        "id_set_hashes": link.ready.get("id_set_hashes"),
        "worker_ready": {
            "populations": link.ready.get("populations"),
            "lesion_id": link.ready.get("lesion_id"),
            "n_outgoing_weights_zeroed":
                link.ready.get("n_outgoing_weights_zeroed")},
        "settle": {"settled": settled, "chunks": settle_chunks},
        "episode_validity": validity,
        "invalid_reason": summary["invalid_reason"],
        "logs": {"brain": "brain_log.jsonl", "body": "body_log.jsonl",
                 "worker": "brain_worker.log",
                 "spike_table": "train.npz"},
        "wall_clock_s": wall,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest,
                                                      indent=2))
    with open(out_dir / "brain_log.jsonl", "w") as fh:
        for row in brain_records:
            fh.write(json.dumps(row) + "\n")
    with open(out_dir / "body_log.jsonl", "w") as fh:
        for row in body_records:
            fh.write(json.dumps(row) + "\n")
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    print(f"[{mode} seed={seed} config={config}] validity={validity} "
          f"chunks={len(body_records)} "
          f"spike_table_sha256={train_sha} wall={wall} s", flush=True)
    return summary


def episode_complete(out_dir):
    """True when a directory holds a completed episode: manifest,
    both logs and summary present, summary marked completed, and the
    log row counts matching the manifest's validity (0 chunks for an
    INVALID episode, n_chunks rows for a VALID one)."""
    out_dir = Path(out_dir)
    try:
        manifest = json.loads((out_dir / "manifest.json").read_text())
        summary = json.loads((out_dir / "summary.json").read_text())
        body = [ln for ln in (out_dir / "body_log.jsonl")
                .read_text().splitlines() if ln.strip()]
        brain = [ln for ln in (out_dir / "brain_log.jsonl")
                 .read_text().splitlines() if ln.strip()]
    except (OSError, ValueError, KeyError):
        return False
    if not summary.get("completed"):
        return False
    n = manifest.get("n_chunks", N_CHUNKS)
    if manifest.get("episode_validity") == "INVALID":
        return len(body) == 0 and len(brain) == 0
    if manifest.get("episode_validity") != "VALID":
        return False
    return len(body) == n and len(brain) == n


# ---------------------------------------------------------------- run order

def run_order(root):
    """The full run set in the section 5.2 order: arm (a) first 5 for
    the anchor, then arm (a) 8005-8019, then arm (b), then arm (c),
    then the intervention configurations."""
    root = Path(root)
    units = []

    def arm_unit(arm, seed):
        return {"kind": "arm", "arm": arm, "config": None, "seed": seed,
                "name": f"arm_{arm}_seed{seed}",
                "out_dir": root / f"arm_{arm}" / f"seed{seed}",
                "run_id": f"part7b-arm_{arm}-{seed}"}

    def config_unit(config, seed):
        return {"kind": "config", "arm": None, "config": config,
                "seed": seed,
                "name": f"{config}_seed{seed}",
                "out_dir": root / config / f"seed{seed}",
                "run_id": f"part7b-{config}-{seed}"}

    for s in ARM_SEEDS[:5]:
        units.append(arm_unit("a", s))
    for s in ARM_SEEDS[5:]:
        units.append(arm_unit("a", s))
    for s in ARM_SEEDS:
        units.append(arm_unit("b", s))
    for s in ARM_SEEDS:
        units.append(arm_unit("c", s))
    for config in CONFIGS:
        for s in INTERVENTION_SEEDS:
            units.append(config_unit(config, s))
    return units


def _stamp():
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime())


def _atomic_write(path, obj):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2) + "\n")
    os.replace(tmp, path)


def _read_anchor_record(root):
    path = Path(root) / "anchor_record.json"
    if not path.exists():
        return None
    return json.loads(path.read_text())


def anchor_mode(root):
    """Section 8.1: run arm (a)'s first 5 episodes (seeds 8000-8004),
    then evaluate the anchor with the analysis script. Completed
    episodes are reused, never re-run. Writes anchor_record.json and
    exits 0 on PASS, 1 on FAIL."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    hashes = code_hashes()
    records = []
    for seed in ARM_SEEDS[:5]:
        out_dir = root / "arm_a" / f"seed{seed}"
        if episode_complete(out_dir):
            print(f"anchor: arm_a seed {seed} already complete, "
                  f"reusing", flush=True)
        else:
            if out_dir.exists() and any(out_dir.iterdir()):
                raise RuntimeError(
                    f"refusing non-empty run directory {out_dir} "
                    f"(a partial anchor attempt: move it aside first)")
            run_episode({"kind": "arm", "arm": "a", "config": None,
                         "seed": seed, "out_dir": out_dir,
                         "run_id": f"part7b-anchor-arm_a-{seed}",
                         "attempt": 1, "n_chunks": N_CHUNKS})
        ep = analysis_7b.load_episode(out_dir)
        manifest = json.loads((out_dir / "manifest.json").read_text())
        if manifest.get("episode_validity") == "INVALID":
            # An INVALID anchor episode has no velocity record, so the
            # anchor as defined over the 5 episodes cannot pass: the
            # episode shows no walking and the mean over the 5 cannot
            # be computed. The anchor FAILS; the section 11 diagnosis
            # path applies. The mean and CI below are over the valid
            # episodes only, descriptive, and do not change the
            # verdict.
            records.append({
                "seed": seed,
                "mean_forward_velocity_10_19_mm_s": None,
                "mean_travel_10_19_mm": None,
                "walking": False,
                "contact": False,
                "contact_chunk": None,
                "missing_fields": ["episode INVALID (settle failure)"],
            })
            continue
        end = analysis_7b.endpoints(ep)
        records.append(end)
    valid = [r for r in records
             if r["mean_forward_velocity_10_19_mm_s"] is not None]
    if len(valid) < 5:
        check = {"band_mm_s": (ANCHOR_REF_MM_S * (1 - ANCHOR_BAND),
                                ANCHOR_REF_MM_S * (1 + ANCHOR_BAND)),
                 "walking_episodes": sum(1 for r in records
                                         if r["walking"]),
                 "passed": False, "discrepancy": False}
    else:
        check = analysis_7b.anchor_check(records)
    vels = [r["mean_forward_velocity_10_19_mm_s"] for r in valid]
    mean_vel = float(np.mean(vels)) if vels else None
    sd = float(np.std(vels, ddof=1)) if len(vels) > 1 else 0.0
    half = (T_CRIT_DF4 * sd / math.sqrt(len(vels))) if vels else None
    record = {
        "check": "Section 8.1 anchor: arm (a) first 5 episodes, seeds "
                 "8000-8004",
        "episodes": [{"seed": r["seed"],
                      "mean_forward_velocity_10_19_mm_s":
                          r["mean_forward_velocity_10_19_mm_s"],
                      "mean_travel_10_19_mm":
                          r["mean_travel_10_19_mm"],
                      "walking": bool(r["walking"]),
                      "contact": bool(r["contact"]),
                      "contact_chunk": r["contact_chunk"],
                      "missing_fields": r["missing_fields"]}
                     for r in records],
        "mean_velocity_10_19_mm_s": mean_vel,
        "ci_95_mm_s": ([mean_vel - half, mean_vel + half]
                       if half is not None else None),
        "ci_95_construction": ("Student-t 95% CI over the "
                               f"{len(vels)} valid per-episode "
                               "velocities (df=4), descriptive; not a "
                               "registered confirmatory interval"),
        "band_mm_s": list(check["band_mm_s"]),
        "walking_episodes": check["walking_episodes"],
        "passed": bool(check["passed"]),
        "discrepancy": bool(check["discrepancy"]),
        "invalid_episodes": 5 - len(valid),
        "discrepancy_note": ("the mean differs from 12.7 mm/s by more "
                             "than 2 mm/s; reported, not a STOP"
                             if check["discrepancy"] else None),
        "invalid_note": ("an INVALID anchor episode means the anchor "
                         "as defined over the 5 episodes cannot pass"
                         if len(valid) < 5 else None),
        "runner_sha256": hashes["run_7b.py"],
        "worker_sha256": hashes["brain_worker_7b.py"],
        "stamp": _stamp(),
    }
    _atomic_write(root / "anchor_record.json", record)
    print(json.dumps({"anchor": record["passed"],
                      "mean_velocity_10_19_mm_s": mean_vel,
                      "ci_95_mm_s": record["ci_95_mm_s"],
                      "band_mm_s": record["band_mm_s"],
                      "walking_episodes": check["walking_episodes"],
                      "discrepancy": bool(check["discrepancy"])},
                     indent=2), flush=True)
    return 0 if record["passed"] else 1


def run_set_mode(root):
    """Run the full set in section 5.2 order, resuming from the
    progress file. Completed episodes are never re-run. A crashed
    attempt is moved aside under <root>/void/ and retried on a later
    restart with a new run_id. The completion marker is written only
    when every planned episode is complete; otherwise an incomplete
    file lists what still needs running. Exits 0 only on completion."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    hashes = code_hashes()
    anchor = _read_anchor_record(root)
    if anchor is None or not anchor.get("passed"):
        raise RuntimeError(
            "the anchor has not passed: run --mode anchor first and "
            "confirm anchor_record.json says passed")
    units = run_order(root)
    progress_path = root / "run_set_progress.json"
    progress = {"run_set": "part7b",
                "runner_sha256": hashes["run_7b.py"],
                "worker_sha256": hashes["brain_worker_7b.py"],
                "started": _stamp(), "updated": _stamp(),
                "anchor_record": "anchor_record.json",
                "episodes": []}
    if progress_path.exists():
        progress = json.loads(progress_path.read_text())
    by_name = {e["unit"]: e for e in progress["episodes"]}
    for unit in units:
        if unit["name"] not in by_name:
            by_name[unit["name"]] = {
                "unit": unit["name"], "arm": unit["arm"],
                "config": unit["config"], "seed": unit["seed"],
                "status": "pending", "dir": str(unit["out_dir"]),
                "run_id": None, "attempt": 0,
                "spike_table_sha256": None,
                "episode_validity": None, "wall_clock_s": None,
                "note": None}
    progress["episodes"] = [by_name[u["name"]] for u in units]
    progress["runner_sha256"] = hashes["run_7b.py"]
    progress["worker_sha256"] = hashes["brain_worker_7b.py"]

    def save():
        progress["updated"] = _stamp()
        _atomic_write(progress_path, progress)

    def void_dir_for(unit, attempt):
        return (root / "void" / unit["name"] / f"attempt{attempt}")

    def attempt_number(unit):
        void_root = root / "void" / unit["name"]
        n = 0
        if void_root.exists():
            n = len([d for d in void_root.iterdir() if d.is_dir()])
        return n + 1

    def arm_a_invalid_seeds():
        invalid = []
        for unit in units:
            if unit["arm"] != "a":
                continue
            entry = by_name[unit["name"]]
            if entry["status"] != "complete":
                return None
            manifest = json.loads(
                (unit["out_dir"] / "manifest.json").read_text())
            if manifest.get("episode_validity") == "INVALID":
                invalid.append(unit["seed"])
        return invalid

    save()
    a_done = False
    for unit in units:
        entry = by_name[unit["name"]]
        if entry["status"] == "complete":
            continue
        # The (b) and (c) phases need every arm (a) episode complete,
        # because the INVALID rule and the replay schedules depend on
        # them. Stop here if any arm (a) episode is still outstanding;
        # a restart retries it first.
        if unit["arm"] in ("b", "c") and not a_done:
            invalid = arm_a_invalid_seeds()
            if invalid is None:
                print("run-set: arm (a) is not fully complete; "
                      "stopping before arm (b)/(c). Restart retries "
                      "the outstanding arm (a) episodes first.",
                      flush=True)
                break
            if len(invalid) == len(ARM_SEEDS):
                print("run-set: every arm (a) episode is INVALID; "
                      "the settle failure is seed-independent and "
                      "the whole run set is void (section 5).",
                      flush=True)
                progress["voided"] = ("all arm (a) episodes INVALID; "
                                      "run set void under section 5")
                save()
                return 1
            rule = analysis_7b.apply_invalid_rule(invalid)
            progress["invalid_rule"] = rule
            print(f"run-set: INVALID rule from arm (a): "
                  f"drop_c={rule['drop_c']} drop_b={rule['drop_b']}",
                  flush=True)
            a_done = True
        if unit["arm"] == "c" and unit["seed"] in progress.get(
                "invalid_rule", {}).get("drop_c", []):
            entry.update({"status": "invalid_by_rule",
                          "note": "arm (a) partner INVALID at the "
                                  "same seed (section 5); not run"})
            save()
            continue
        if unit["arm"] == "b" and unit["seed"] in progress.get(
                "invalid_rule", {}).get("drop_b", []):
            entry.update({"status": "removed_no_schedule",
                          "note": "arm (a) episode "
                                  f"{analysis_7b.derangement(unit['seed'])}"
                                  " is INVALID, so this episode loses "
                                  "its schedule (section 5); not run"})
            save()
            continue
        if unit["arm"] == "b":
            source = root / "arm_a" / (
                f"seed{analysis_7b.derangement(unit['seed'])}")
            unit["replay_source"] = source
        out_dir = unit["out_dir"]
        if episode_complete(out_dir):
            summary = json.loads(
                (out_dir / "summary.json").read_text())
            entry.update({"status": "complete",
                          "run_id": summary.get("run_id"),
                          "attempt": summary.get("attempt"),
                          "spike_table_sha256":
                              summary.get("spike_table_sha256"),
                          "episode_validity":
                              summary.get("episode_validity"),
                          "wall_clock_s": summary.get("wall_clock_s"),
                          "note": "reused from an earlier run"})
            save()
            continue
        attempt = attempt_number(unit)
        if out_dir.exists() and any(out_dir.iterdir()):
            void = void_dir_for(unit, attempt)
            void.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(out_dir), str(void))
            print(f"run-set: voided partial attempt at {out_dir} "
                  f"(moved to {void})", flush=True)
        run_id = f"{unit['run_id']}-attempt{attempt}"
        print(f"run-set: {unit['name']} attempt {attempt} "
              f"(run_id {run_id})", flush=True)
        try:
            summary = run_episode({**unit, "run_id": run_id,
                                   "attempt": attempt,
                                   "n_chunks": N_CHUNKS})
        except Exception as exc:
            void = void_dir_for(unit, attempt)
            void.parent.mkdir(parents=True, exist_ok=True)
            if out_dir.exists():
                shutil.move(str(out_dir), str(void))
            entry.update({"status": "voided", "attempt": attempt,
                          "note": f"attempt voided: {exc!r}"})
            print(f"run-set: {unit['name']} attempt {attempt} voided: "
                  f"{exc!r}", flush=True)
            save()
            continue
        entry.update({"status": "complete", "run_id": run_id,
                      "attempt": attempt,
                      "spike_table_sha256":
                          summary.get("spike_table_sha256"),
                      "episode_validity":
                          summary.get("episode_validity"),
                      "wall_clock_s": summary.get("wall_clock_s"),
                      "note": None})
        save()
    statuses = [e["status"] for e in progress["episodes"]]
    done = sum(1 for s in statuses if s == "complete")
    invalid = sum(1 for e in progress["episodes"]
                  if e["episode_validity"] == "INVALID")
    invalid_by_rule = sum(1 for s in statuses if s == "invalid_by_rule")
    removed = sum(1 for s in statuses if s == "removed_no_schedule")
    pending = [e["unit"] for e in progress["episodes"]
               if e["status"] not in ("complete", "invalid_by_rule",
                                      "removed_no_schedule")]
    if pending:
        _atomic_write(root / "run_set_incomplete.json", {
            "run_set": "part7b",
            "completed_episodes": done,
            "invalid_episodes": invalid,
            "invalid_by_rule": invalid_by_rule,
            "removed_no_schedule": removed,
            "still_to_run": pending,
            "note": "restart with --mode run-set to retry these in "
                    "the pre-registered order with new run_ids",
            "stamp": _stamp()})
        print(f"run-set: incomplete; {done} complete, "
              f"{len(pending)} still to run: {pending}", flush=True)
        return 1
    first = by_name["arm_a_seed8000"]
    marker = {
        "run_set": "part7b",
        "completed": True,
        "n_episodes_planned": len(units),
        "n_episodes_complete": done,
        "invalid_episodes": invalid,
        "invalid_by_rule": invalid_by_rule,
        "removed_no_schedule": removed,
        "invalid_rate": invalid / len(units) if units else None,
        "first_episode_wall_clock_s": first.get("wall_clock_s"),
        "runner_sha256": hashes["run_7b.py"],
        "worker_sha256": hashes["brain_worker_7b.py"],
        "anchor_record": "anchor_record.json",
        "stamp": _stamp(),
    }
    _atomic_write(root / "run_set_complete.json", marker)
    print(f"run-set: complete; {done} episodes, {invalid} INVALID, "
          f"{invalid_by_rule} invalid by rule, {removed} removed "
          f"(no schedule)", flush=True)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True,
                    choices=("episode", "anchor", "run-set"))
    ap.add_argument("--arm", choices=("a", "b", "c"))
    ap.add_argument("--config", choices=CONFIGS)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--root", type=Path)
    ap.add_argument("--replay-source", type=Path)
    ap.add_argument("--n-chunks", type=int, default=N_CHUNKS)
    ap.add_argument("--verify", action="store_true",
                    help="verification run only (not a registered "
                         "episode): permits an unregistered seed and "
                         "marks the manifest run_kind 'verification'")
    args = ap.parse_args()
    if args.mode == "episode":
        if bool(args.arm) == bool(args.config):
            raise SystemExit("episode mode needs exactly one of "
                             "--arm or --config")
        if args.seed is None or args.out is None:
            raise SystemExit("episode mode needs --seed and --out")
        if args.arm == "b" and args.replay_source is None:
            raise SystemExit("arm (b) needs --replay-source, the arm "
                             "(a) episode directory it replays")
        if not args.verify:
            if args.arm is not None and args.seed not in ARM_SEEDS:
                raise SystemExit(f"arm seeds are 8000-8019, got "
                                 f"{args.seed}")
            if args.config is not None and args.seed not in \
                    INTERVENTION_SEEDS:
                raise SystemExit(f"intervention seeds are 8100-8119, "
                                 f"got {args.seed}")
        unit = {"kind": "arm" if args.arm else "config",
                "arm": args.arm, "config": args.config,
                "seed": args.seed, "out_dir": args.out,
                "run_id": (f"part7b-arm_{args.arm}-{args.seed}"
                           if args.arm else
                           f"part7b-{args.config}-{args.seed}"),
                "attempt": 1, "n_chunks": args.n_chunks,
                "replay_source": args.replay_source,
                "run_kind": "verification" if args.verify else "episode"}
        run_episode(unit)
        return 0
    if args.mode == "anchor":
        if args.root is None:
            raise SystemExit("anchor mode needs --root")
        return anchor_mode(args.root)
    if args.mode == "run-set":
        if args.root is None:
            raise SystemExit("run-set mode needs --root")
        return run_set_mode(args.root)
    raise SystemExit(f"unknown mode {args.mode}")


if __name__ == "__main__":
    sys.exit(main())
