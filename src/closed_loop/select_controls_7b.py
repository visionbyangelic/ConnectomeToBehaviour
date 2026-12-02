"""Part 7b matched-control set selection (preregistration draft section 5.4).

I select the five matched-control sets C-aDN-1 to C-aDN-5 for the targeted
aDN lesion (L-aDN: aDN1 + aDN2-left), under selection seed 8300, from one
NumPy PCG64 stream. I run this once, at the freeze, before any Part 7b
intervention episode exists; the artefact (matched_controls_7b.csv and
matched_controls_7b.json, written next to this script) is hashed into the
freeze record.

Registered procedure (draft section 5.4), as I implement it here:

- Candidate pool: every v630 neuron except the targeted aDN set, every
  driven population (sugar L/R, bitter, water, Ir94e, JON-CE/F/D_m/all),
  MN9, the three-inhibitory set, aBN1. I reuse the frozen feature-table
  builder from the Part 5/7 selection script (build_features, passes,
  set_summary, read_set, EXCLUSION_FILES, FEATURES): I do not re-derive
  the features. They come from frozen artefacts only (Part 1
  connectivity + Part 3 primary-run rates).
- Generation: the random number generator is NumPy's PCG64 generator,
  seeded once with 8300 (numpy.random.default_rng(8300)), a single
  stream. Draws proceed in order from that stream; draw number k is the
  k-th draw from the stream, labelled sub-seed 8300 + k, so the first
  candidate set is drawn under sub-seed 8301 and the 500th under 8800.
  The sub-seeds are labels for draws from the one stream, not separate
  seeds. The stream always completes all 500 draws.
- Sampling call (the draft pins the stream and uniform drawing, not the
  call; I record the call I use here so the run is reproducible from
  this file alone): each draw calls rng.choice(pool_n, size=2,
  replace=False) on the candidate-pool positions, where rng is the one
  default_rng(8300) stream and pool_n is the candidate-pool size. The
  two drawn positions are then listed in ascending FlyWire ID order.
  The draw proposes the set; the deterministic one-to-one assignment
  then measures that set's distance to the target. The draw does not
  use distance, and the assignment does not draw.
- Distance: for a candidate set S and target T, the minimum over the
  two one-to-one assignments of the sum of the two Euclidean distances
  in the standardised feature space (each feature normalised by its
  pooled standard deviation across all candidate-pool neurons). An
  exact tie between the two assignments is broken by pairing the lower
  FlyWire ID pool neuron with the lower FlyWire ID target neuron; the
  distance value is the same either way, and I record which assignment
  I used.
- Acceptance: the first five candidate sets passing all tolerances and
  overlapping no already accepted set are the controls. A set sharing a
  neuron with an already accepted set is discarded and the stream
  advances to the next sub-seed (the sub-seed is spent, never redrawn).
  A set failing any acceptance tolerance is likewise discarded and the
  stream advances.
- Tolerances (as the Part 7 freeze fixed them): set size exactly 2;
  mean in-degree and mean out-degree within plus or minus 25 percent of
  the target's; excitatory fraction within plus or minus 0.10 of the
  target's; mean baseline rate within plus or minus 25 percent of the
  target's or plus or minus 5 Hz, whichever is wider.
- Fallback (registered): if fewer than five candidate sets pass the
  tolerances among the 500 draws, the five lowest-distance candidate
  sets among all 500 draws are used, selected greedily in ascending
  distance, skipping any set that shares a neuron with an already
  selected set, until five non-overlapping sets are selected. Ties in
  distance are broken by the lower first neuron ID, then the lower
  second neuron ID (sets are listed in ascending neuron ID order).
  Tolerance failures do not rank: only distance ranks, among all 500
  draws, after the non-overlap rule. No tolerance is widened.

Usage (brain env):
    python select_controls_7b.py
Writes matched_controls_7b.csv / matched_controls_7b.json beside this
file and prints their SHA-256 hashes.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(HERE))
from brain_model.data.loader import load_connectome  # noqa: E402
from select_controls import (  # noqa: E402
    EXCLUSION_FILES,
    FEATURES,
    build_features,
    passes,
    read_set,
    set_summary,
)

SELECTION_SEED = 8300
N_DRAWS = 500
STREAM = [SELECTION_SEED + 1, SELECTION_SEED + N_DRAWS]  # 8301-8800
TARGET_FILES = ["adn1.csv", "adn2_left.csv"]
SAMPLING_CALL = "rng.choice(pool_n, size=2, replace=False)"


def set_distance(pool_z, target_z, i, j, id_i, id_j, target_ids):
    """Minimum over the two one-to-one assignments of the summed
    Euclidean distances. Returns (distance, assignment), where
    assignment is a pair (pool neuron id, target neuron id) listing
    which pool neuron is matched to which target neuron, in pool-ID
    order. An exact tie pairs the lower pool ID with the lower
    target ID."""
    d_a = float(np.linalg.norm(pool_z[i] - target_z[0])
                + np.linalg.norm(pool_z[j] - target_z[1]))
    d_b = float(np.linalg.norm(pool_z[i] - target_z[1])
                + np.linalg.norm(pool_z[j] - target_z[0]))
    if d_a < d_b:
        return d_a, [(id_i, target_ids[0]), (id_j, target_ids[1])]
    if d_b < d_a:
        return d_b, [(id_i, target_ids[1]), (id_j, target_ids[0])]
    # exact tie: lower pool ID to lower target ID
    lo, hi = sorted(target_ids)
    if id_i < id_j:
        return d_a, [(id_i, lo), (id_j, hi)]
    return d_a, [(id_j, lo), (id_i, hi)]


def imbalance(summary, target):
    """Achieved imbalance per the draft section 5.3 criteria: the
    signed difference of each matched quantity against the target,
    in percent for the degree and rate means and in points for the
    excitatory fraction."""
    return {
        "mean_in_degree_pct": 100.0 * (summary["mean_in_degree"]
                                       - target["mean_in_degree"])
                               / target["mean_in_degree"],
        "mean_out_degree_pct": 100.0 * (summary["mean_out_degree"]
                                        - target["mean_out_degree"])
                                / target["mean_out_degree"],
        "excitatory_fraction_diff": (summary["excitatory_fraction"]
                                     - target["excitatory_fraction"]),
        "mean_baseline_rate_hz_diff": (summary["mean_baseline_rate_hz"]
                                       - target["mean_baseline_rate_hz"]),
    }


def main():
    data, feats = build_features()
    excluded = set()
    for name in EXCLUSION_FILES:
        excluded.update(read_set(name))
    pool_mask = np.array([int(fid) not in excluded for fid in data.ids])
    pool_idx = np.flatnonzero(pool_mask)
    pool_n = len(pool_idx)
    pool_ids = data.ids[pool_idx]
    target_idx = data.index_of(read_set(TARGET_FILES[0])
                               + read_set(TARGET_FILES[1]))
    target_ids = [int(x) for x in data.ids[target_idx]]
    target = set_summary(feats, target_idx)

    sd = {f: float(np.std(feats[f][pool_idx])) for f in FEATURES}
    pool_z = np.column_stack([feats[f][pool_idx] / sd[f] for f in FEATURES])
    target_z = np.column_stack([feats[f][target_idx] / sd[f] for f in FEATURES])

    rng = np.random.default_rng(SELECTION_SEED)
    drawn = []
    accepted = []
    accepted_neurons = set()
    for k in range(1, N_DRAWS + 1):
        pair = rng.choice(pool_n, size=2, replace=False)
        i, j = int(pair[0]), int(pair[1])
        # list the set in ascending FlyWire ID order
        if pool_ids[j] < pool_ids[i]:
            i, j = j, i
        member_idx = pool_idx[[i, j]]
        member_ids = [int(x) for x in data.ids[member_idx]]
        summary = set_summary(feats, member_idx)
        ok, checks = passes(summary, target)
        dist, assignment = set_distance(pool_z, target_z, i, j,
                                        member_ids[0], member_ids[1],
                                        target_ids)
        overlaps = bool(set(member_ids) & accepted_neurons)
        # the first five passing, non-overlapping sets are the controls;
        # later passing draws are recorded but not accepted, and the
        # stream still completes all 500 draws
        is_accepted = bool(ok) and not overlaps and len(accepted) < 5
        rec = {"sub_seed": SELECTION_SEED + k,
               "member_flywire_ids": member_ids,
               "distance": dist,
               "assignment": [[int(a), int(b)] for a, b in assignment],
               "summary": summary,
               "imbalance": imbalance(summary, target),
               "checks": checks,
               "passed": bool(ok),
               "overlaps_accepted_set": overlaps,
               "accepted": is_accepted}
        drawn.append(rec)
        if is_accepted:
            accepted.append(rec)
            accepted_neurons.update(member_ids)

    n_passing = sum(1 for d in drawn if d["passed"])
    fallback = len(accepted) < 5
    shortfall = False
    if fallback:
        ranked = sorted(drawn, key=lambda d: (d["distance"],
                                              d["member_flywire_ids"][0],
                                              d["member_flywire_ids"][1]))
        chosen, used = [], set()
        for d in ranked:
            if set(d["member_flywire_ids"]) & used:
                continue
            chosen.append(d)
            used.update(d["member_flywire_ids"])
            if len(chosen) == 5:
                break
        shortfall = len(chosen) < 5
        accepted = chosen

    record = {
        "what": "Part 7b matched-control sets artefact (preregistration "
                "draft section 5.4), generated at the 7b freeze, before "
                "any Part 7b intervention episode",
        "selection_seed": SELECTION_SEED,
        "stream": STREAM,
        "sampling_call": SAMPLING_CALL,
        "n_draws": N_DRAWS,
        "pool_size": int(pool_n),
        "features": FEATURES,
        "target": target,
        "target_flywire_ids": target_ids,
        "n_passing_draws": n_passing,
        "n_accepted": len(accepted),
        "accepted_via_fallback": fallback,
        "shortfall_fewer_than_five_drawn": shortfall,
        "draws": drawn,
        "control_sets": accepted,
    }

    rows = []
    for k, s in enumerate(accepted, start=1):
        for fid in s["member_flywire_ids"]:
            i = int(data.index_of([fid])[0])
            rows.append({"control_set": f"C-aDN-{k}",
                         "sub_seed": s["sub_seed"], "flywire_id": fid,
                         **{f: float(feats[f][i]) for f in FEATURES}})
    csv_path = HERE / "matched_controls_7b.csv"
    with open(csv_path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    json_path = HERE / "matched_controls_7b.json"
    json_path.write_text(json.dumps(record, indent=2) + "\n")
    print(f"draws={N_DRAWS} passing={n_passing} "
          f"accepted={len(accepted)} fallback={fallback} "
          f"shortfall={shortfall}")
    for p in (csv_path, json_path):
        print(p.name, hashlib.sha256(p.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
