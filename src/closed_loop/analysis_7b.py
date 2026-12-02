"""Part 7b analysis: walk/halt endpoints, the halt measurement, and the
registered inference.

I wrote this to carry out docs/walk_halt_preregistration_DRAFT.md for the
walk/halt freeze: section 6 (endpoints 1 to 7 and the walking definition),
section 6.1 (the halt measurement: pre-contact baseline rule, the fall
detector, the halt chunk, the observation window, the eight pre-written
readings, the 5-chunk lag bound, the false-fall acceptance rule),
section 7 (inference: percentile bootstrap with 10,000 resamples over
seeds, permutation p-values with B = 10,000 and the sign-flip
construction per family member, Holm across the six-member family, or
the four-member family if no lesion members run, TOST equivalence
bounds, the precision projection with N-extension), section 8.2/8.3/8.4
(the decision rules and readings), section 8.1 (the anchor check), and
section 5.2 (run order, so the script knows which runs belong to which
comparison). It does not run episodes and it does not touch the Part 5/7
feeding analysis in analysis.py, which implements none of these
endpoints.

Record format it reads. One episode is one directory holding
body_log.jsonl, brain_log.jsonl and manifest.json, the same layout as the
Part 5/7 runs, with the seed read from manifest scenario seed. The body
rows it uses, with the spelling I verified on a real Part 5 record in
brackets:

  chunk, thorax_xyz_mm [x, y, z] in mm [verified],
  food_contact_at_chunk_end, the front-tarsus food-contact event state
      at the chunk end [new for this freeze; the script also accepts
      food_event_at_chunk_end, and falls back to
      taste_event_at_chunk_end with the fallback named in the output,
      because the Part 5 body log carries only that field],
  thorax_heading_rad, thorax heading in radians [new for this freeze;
      heading_rad or a thorax_quat quaternion are accepted too],
  leg_contact_flags, six booleans in leg order L1, R1, L2, R2, L3, R3
      [new for this freeze],
  contact_transitions, per-chunk leg-contact transition count [the Part
      2b counting rule; computed from the flags when it is not logged],
  travel_mm, thorax travel in the chunk [the Part 2b field; computed
      from thorax positions when it is not logged].

The brain rows it uses: chunk, counts adn1 and counts adn2_left [both
verified in the Part 5 brain log and in the Part 2b episode files].
A second loader reads the Part 2b single-file episode records
(results/first_loop/ep_*.json), which carry travel_mm, counts and the
decoder rate but no food contact, no heading and no leg flags; endpoints
that need those fields come back as None on such records, never
invented.

Choices I had to fix because the preregistration points at them without
spelling out the arithmetic:

  Forward speed per chunk is the thorax xy displacement magnitude in
  that chunk divided by 0.1 s, the same quantity Part 2b logged as
  travel_mm. Under the symmetric command the displacement is forward,
  and yaw rate (endpoint 4) is the separate check on that. This keeps
  the anchor check on the same quantity as its 12.7 mm/s reference,
  which was computed from travel_mm.
  Chunk 0 travel comes from travel_mm when it is logged; otherwise it
  is 0, because the record holds no pre-chunk thorax position.
  The aDN fall search starts at the contact chunk, the first chunk of
  the observation window, and a fall needs its full 3-chunk run inside
  chunks 0 to 99. The halt search likewise starts at the contact chunk
  and needs its full 2-chunk run inside the episode.
  Bootstrap streams are spawned from SeedSequence(20261137) in family
  order, so each comparison gets its own fixed stream under the one
  declared bootstrap seed.
  A missing field never becomes a zero or a guess: the endpoint that
  needs it is None, and the output names the missing field.

Run with --self-test to verify every endpoint, every one of the eight
halt readings, and the inference on synthetic episode records with
known values, plus the loaders on real records when they are on disk.
That check must pass before this script touches real outputs.
"""
import json
import math
from pathlib import Path

import numpy as np

CHUNK_S = 0.1
N_CHUNKS = 100
WALKING_PHASE = range(4, 100)
ANCHOR_WINDOW = range(10, 20)
BASELINE_CHUNKS = 10
VALID_BASELINE_LO_HZ = 20.0
VALID_BASELINE_HI_HZ = 40.0
FALL_FRACTION = 0.5
FALL_RUN = 3
HALT_SPEED_MM_S = 0.5
HALT_RUN = 2
MAX_LAG_CHUNKS = 5
TRIPOD_SPEED_MM_S = 2.0
WALKING_TRAVEL_MM = 0.5
ANCHOR_REF_MM_S = 12.7
ANCHOR_BAND = 0.25
ANCHOR_DISCREPANCY_MM_S = 2.0
B_PERM = 10_000
B_BOOT = 10_000
BOOT_SEED = 20261137
FALSE_FALL_UPPER = 0.059
LEG_ORDER = ("L1", "R1", "L2", "R2", "L3", "R3")
# Tripod A: L1, R2, L3 in contact, R1, L2, R3 off. Tripod B: the reverse.
# Flag indices follow LEG_ORDER, so A is {0, 3, 4} on and B is {1, 2, 5} on.
TRIPOD_A_ON = frozenset((0, 3, 4))
TRIPOD_B_ON = frozenset((1, 2, 5))
PERM_SEEDS = {  # section 7 seed table, in family order
    "ac_velocity": 8801, "ac_distance": 8802,
    "ab_velocity": 8803, "ab_distance": 8804,
    "lesion_velocity": 8805, "lesion_distance": 8806,
}
FAMILY_ORDER = ["ac_velocity", "ac_distance", "ab_velocity",
                "ab_distance", "lesion_velocity", "lesion_distance"]
ARM_FAMILY = ["ac_velocity", "ac_distance", "ab_velocity", "ab_distance"]
HALT_READINGS = (
    "No contact",
    "Contact, no valid baseline",
    "Valid baseline, no aDN fall, no body halt",
    "Valid baseline, aDN fall, no body halt",
    "Valid baseline, body halt, no aDN fall",
    "aDN fall precedes body halt",
    "aDN fall precedes body halt by more than the lag bound",
    "Body halt precedes or coincides with aDN fall",
)


# ---------------------------------------------------------------- loaders
def load_episode(run_dir):
    """One 7b episode directory: body_log.jsonl, brain_log.jsonl,
    manifest.json. Returns body rows, brain rows, manifest, seed, and
    a note naming the food-event field actually found."""
    run_dir = Path(run_dir)
    body = [json.loads(ln) for ln in
            (run_dir / "body_log.jsonl").read_text().splitlines()
            if ln.strip()]
    brain = [json.loads(ln) for ln in
             (run_dir / "brain_log.jsonl").read_text().splitlines()
             if ln.strip()]
    manifest = json.loads((run_dir / "manifest.json").read_text())
    body.sort(key=lambda r: r["chunk"])
    brain.sort(key=lambda r: r["chunk"])
    seed = manifest.get("seed")
    if seed is None:
        seed = manifest["scenario"]["seed"]
    return {"body": body, "brain": brain, "manifest": manifest,
            "seed": seed}


def load_episode_json(path):
    """A Part 2b single-file episode record (results/first_loop/ep_*.json).
    Its chunks carry travel_mm, counts and the decoder rate, but no food
    contact, no heading and no leg flags; endpoints that need those
    fields come back as None."""
    rec = json.loads(Path(path).read_text())
    body, brain = [], []
    for c in rec["chunks"]:
        body.append({"chunk": c["chunk"],
                     "travel_mm": c["travel_mm"],
                     "contact_transitions": c["contact_transitions"]})
        brain.append({"chunk": c["chunk"], "counts": c["counts"]})
    return {"body": body, "brain": brain,
            "manifest": {"part": rec.get("part"), "mode": rec.get("mode")},
            "seed": rec["seed"]}


def load_episodes(dir_by_seed):
    """dir_by_seed: {seed: episode directory}. Returns {seed: episode}."""
    return {seed: load_episode(d) for seed, d in dir_by_seed.items()}


# ---------------------------------------------------------------- helpers
def _wrap_angle(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def _first_run_below(values, threshold, start, run):
    """First start index k >= start with values[k:k+run] all below the
    threshold and the whole run inside the series. None if there is
    none."""
    for k in range(start, len(values) - run + 1):
        if all(v < threshold for v in values[k:k + run]):
            return k
    return None


def _heading_from_quat(q):
    w, x, y, z = q
    return math.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z))


# ------------------------------------------------------- per-chunk series
def _food_event_series(ep):
    """Food-contact event state per chunk, by chunk index. Returns the
    series and the field name it came from, so a fallback is visible in
    the output rather than silent."""
    body = ep["body"]
    field = None
    for cand in ("food_contact_at_chunk_end", "food_event_at_chunk_end",
                 "taste_event_at_chunk_end"):
        if body and cand in body[0]:
            field = cand
            break
    n = max((r["chunk"] for r in body), default=-1) + 1
    series = [False] * n
    if field is None:
        return series, "none"
    by_chunk = {r["chunk"]: bool(r[field]) for r in body}
    for k in range(n):
        series[k] = by_chunk.get(k, False)
    return series, field


def _travel_series(ep):
    """Thorax travel in mm per chunk, by chunk index. Prefers the logged
    travel_mm; otherwise the thorax xy displacement between consecutive
    chunk-end positions, with chunk 0 as 0 because the record holds no
    pre-chunk position. Returns the series and the basis used."""
    body = ep["body"]
    n = max((r["chunk"] for r in body), default=-1) + 1
    if body and "travel_mm" in body[0]:
        by_chunk = {r["chunk"]: float(r["travel_mm"]) for r in body}
        return [by_chunk.get(k, 0.0) for k in range(n)], "travel_mm"
    pos = {r["chunk"]: r["thorax_xyz_mm"] for r in body
           if "thorax_xyz_mm" in r}
    if len(pos) < 2:
        return None, "none"
    series = [0.0] * n
    for k in range(1, n):
        if k in pos and k - 1 in pos:
            dx = pos[k][0] - pos[k - 1][0]
            dy = pos[k][1] - pos[k - 1][1]
            series[k] = math.hypot(dx, dy)
    return series, "thorax_xyz_mm"


def _heading_series(ep):
    """Thorax heading in radians per chunk, or None when the record logs
    no heading source. Heading is never derived from displacement
    direction: that would invent the measurement the yaw endpoint is
    meant to check."""
    body = ep["body"]
    n = max((r["chunk"] for r in body), default=-1) + 1
    if body and "thorax_heading_rad" in body[0]:
        by_chunk = {r["chunk"]: float(r["thorax_heading_rad"])
                    for r in body}
        return [by_chunk.get(k) for k in range(n)]
    if body and "heading_rad" in body[0]:
        by_chunk = {r["chunk"]: float(r["heading_rad"]) for r in body}
        return [by_chunk.get(k) for k in range(n)]
    if body and "thorax_quat" in body[0]:
        out = []
        for r in body:
            out.append(_heading_from_quat(r["thorax_quat"])
                       if r.get("thorax_quat") is not None else None)
        by_chunk = {r["chunk"]: h for r, h in zip(body, out)}
        return [by_chunk.get(k) for k in range(n)]
    return None


def _leg_flags(ep):
    """Six leg-contact flags per chunk, in LEG_ORDER, or None when the
    record does not log them."""
    body = ep["body"]
    if not body or "leg_contact_flags" not in body[0]:
        return None
    n = max((r["chunk"] for r in body), default=-1) + 1
    by_chunk = {}
    for r in body:
        flags = r["leg_contact_flags"]
        if len(flags) != 6:
            raise ValueError("leg_contact_flags must hold six flags, "
                             "chunk %s holds %s" % (r["chunk"], len(flags)))
        by_chunk[r["chunk"]] = tuple(bool(f) for f in flags)
    return [by_chunk.get(k) for k in range(n)]


def _transition_counts(ep, leg_flags):
    """Per-chunk leg-contact transition count. Prefers the logged count;
    otherwise counts flag changes between consecutive chunks."""
    body = ep["body"]
    n = max((r["chunk"] for r in body), default=-1) + 1
    if body and "contact_transitions" in body[0]:
        by_chunk = {r["chunk"]: int(r["contact_transitions"]) for r in body}
        return [by_chunk.get(k, 0) for k in range(n)]
    if leg_flags is None:
        return None
    out = [0] * n
    for k in range(1, n):
        if leg_flags[k] is not None and leg_flags[k - 1] is not None:
            out[k] = sum(1 for a, b in zip(leg_flags[k], leg_flags[k - 1])
                         if a != b)
    return out


def _adn_counts(ep):
    """Per-chunk (adn1, adn2_left) spike counts, by chunk index."""
    brain = ep["brain"]
    n = max((r["chunk"] for r in brain), default=-1) + 1
    by_chunk = {}
    for r in brain:
        counts = r["counts"]
        by_chunk[r["chunk"]] = (int(counts.get("adn1", 0)),
                                int(counts.get("adn2_left", 0)))
    return [by_chunk.get(k, (0, 0)) for k in range(n)]

# ---------------------------------------------------------------- endpoints
def endpoints(ep):
    """Per-episode endpoints, preregistration section 6.

    1 mean forward velocity (mm/s) over chunks 4-99, from thorax
      positions per chunk (per-chunk travel / 0.1 s; see the module
      header for why the magnitude is the forward speed here).
    2 distance travelled (mm) over the episode, total thorax travel.
    3 aDN firing rates (Hz): pooled aDN1 plus aDN2-left rate per chunk
      and mean over chunks 4-99, the two neurons alongside, never
      pooled with any other population.
    4 yaw rate (rad/s): mean absolute per-chunk change in thorax
      heading over chunks 4-99; None when the record logs no heading.
    5 halt latency (chunks and seconds): from the food-contact onset
      chunk to the first chunk where forward speed falls below 0.5 mm/s
      and stays below for at least 2 consecutive chunks. No contact
      means no halt latency; contact with no halt inside the episode
      is recorded as no-halt, with the count reported.
    6 contact occurrence and contact chunk: the chunk at whose end the
      food-contact event state is first ON.
    7 tripod coordination index: over walking chunks (forward speed
      above 2 mm/s), the fraction whose six-leg pattern matches one of
      the two alternating tripod sets, with the walking-chunk count
      alongside; None when the record logs no leg flags.
    Also carried: the per-episode walking rule (mean travel over chunks
    10-19 above 0.5 mm per chunk), the halt chunk, and the fields the
    record did not supply, so nothing missing is hidden.
    """
    travel, travel_basis = _travel_series(ep)
    if travel is None:
        raise ValueError("episode has neither travel_mm nor thorax_xyz_mm")
    n = len(travel)
    speed = [t / CHUNK_S for t in travel]
    event, event_field = _food_event_series(ep)
    heading = _heading_series(ep)
    leg_flags = _leg_flags(ep)
    adn = _adn_counts(ep)
    pooled = [(a + b) / CHUNK_S for a, b in adn]
    adn1 = [a / CHUNK_S for a, _ in adn]
    adn2 = [b / CHUNK_S for _, b in adn]

    def mean_over(values, chunks):
        vals = [values[k] for k in chunks if k < len(values)]
        return float(np.mean(vals)) if vals else None

    vel = mean_over(speed, WALKING_PHASE)
    vel_10_19 = mean_over(speed, ANCHOR_WINDOW)
    travel_10_19 = mean_over(travel, ANCHOR_WINDOW)
    distance = float(sum(travel))
    # contact chunk: first chunk whose end-state has the event ON
    contact_chunk = next((k for k, on in enumerate(event) if on), None)
    contact = contact_chunk is not None
    # halt chunk: first chunk from contact onset with speed below
    # 0.5 mm/s for at least 2 consecutive chunks
    halt_chunk = None
    no_halt = False
    if contact:
        halt_chunk = _first_run_below(speed, HALT_SPEED_MM_S,
                                      contact_chunk, HALT_RUN)
        no_halt = halt_chunk is None
    if halt_chunk is not None:
        halt_latency_chunks = halt_chunk - contact_chunk
        halt_latency_s = halt_latency_chunks * CHUNK_S
    else:
        halt_latency_chunks = None
        halt_latency_s = None
    # yaw rate: per-chunk wrapped heading change over chunks 4-99
    if heading is None or any(h is None for h in heading):
        yaw = None
    else:
        diffs = [abs(_wrap_angle(heading[k] - heading[k - 1])) / CHUNK_S
                 for k in WALKING_PHASE if k >= 1]
        yaw = float(np.mean(diffs)) if diffs else None
    # tripod index over walking chunks (speed above 2 mm/s)
    if leg_flags is None:
        tripod, tripod_walking = None, 0
    else:
        walking = [k for k in range(n)
                   if k < len(speed) and speed[k] > TRIPOD_SPEED_MM_S
                   and leg_flags[k] is not None]
        tripod_walking = len(walking)
        if tripod_walking == 0:
            tripod = None
        else:
            hits = 0
            for k in walking:
                on = frozenset(i for i, f in enumerate(leg_flags[k]) if f)
                if on == TRIPOD_A_ON or on == TRIPOD_B_ON:
                    hits += 1
            tripod = hits / tripod_walking
    missing = []
    if event_field == "none":
        missing.append("food_contact_at_chunk_end")
    if heading is None:
        missing.append("thorax_heading_rad")
    if leg_flags is None:
        missing.append("leg_contact_flags")
    if travel_basis != "travel_mm":
        missing.append("travel_mm")
    return {
        "seed": ep["seed"],
        "n_chunks": n,
        "mean_forward_velocity_mm_s": vel,
        "mean_forward_velocity_10_19_mm_s": vel_10_19,
        "mean_travel_10_19_mm": travel_10_19,
        "distance_travelled_mm": distance,
        "adn_pooled_rate_mean_hz": mean_over(pooled, WALKING_PHASE),
        "adn1_rate_mean_hz": mean_over(adn1, WALKING_PHASE),
        "adn2_left_rate_mean_hz": mean_over(adn2, WALKING_PHASE),
        "adn_pooled_rates_hz": pooled,
        "mean_abs_yaw_rate_rad_s": yaw,
        "walking": bool(travel_10_19 is not None
                        and travel_10_19 > WALKING_TRAVEL_MM),
        "halt_latency_chunks": halt_latency_chunks,
        "halt_latency_s": halt_latency_s,
        "halt_chunk": halt_chunk,
        "no_halt": bool(no_halt),
        "contact": bool(contact),
        "contact_chunk": contact_chunk,
        "tripod_index": tripod,
        "tripod_walking_chunks": tripod_walking,
        "speed_mm_s": speed,
        "travel_mm": travel,
        "food_event_field": event_field,
        "travel_basis": travel_basis,
        "missing_fields": missing,
    }


# ------------------------------------------------------- halt measurement
def halt_reading(ep, ep_endpoints=None):
    """The section 6.1 halt measurement for one arm (a) episode.

    Pre-contact baseline: pooled aDN rate mean over chunks
    [contact-10, contact-1]. Valid only when the contact chunk is at
    least 14 (so all ten baseline chunks are post-pulse feedback
    chunks, chunk 4 onward) and the baseline is between 20 and 40 Hz
    inclusive. aDN fall chunk: first chunk from the contact chunk where
    the pooled rate falls below 50% of the baseline and stays below for
    at least 3 consecutive chunks. Halt chunk: the endpoint 5 halt
    chunk. Observation window: contact chunk to chunk 99. Returns one
    of the eight pre-written readings, with the numbers behind it.
    """
    r = ep_endpoints if ep_endpoints is not None else endpoints(ep)
    pooled = r["adn_pooled_rates_hz"]
    contact_chunk = r["contact_chunk"]
    halt_chunk = r["halt_chunk"]
    if contact_chunk is None:
        return {"reading": "No contact", "contact_chunk": None,
                "baseline_hz": None, "baseline_valid": False,
                "fall_chunk": None, "halt_chunk": None, "lag_chunks": None}
    if contact_chunk < 4 + BASELINE_CHUNKS:
        return {"reading": "Contact, no valid baseline",
                "contact_chunk": contact_chunk, "baseline_hz": None,
                "baseline_valid": False, "fall_chunk": None,
                "halt_chunk": halt_chunk, "lag_chunks": None}
    baseline = float(np.mean(
        pooled[contact_chunk - BASELINE_CHUNKS:contact_chunk]))
    valid = VALID_BASELINE_LO_HZ <= baseline <= VALID_BASELINE_HI_HZ
    if not valid:
        return {"reading": "Contact, no valid baseline",
                "contact_chunk": contact_chunk, "baseline_hz": baseline,
                "baseline_valid": False, "fall_chunk": None,
                "halt_chunk": halt_chunk, "lag_chunks": None}
    threshold = FALL_FRACTION * baseline
    fall_chunk = _first_run_below(pooled, threshold, contact_chunk,
                                  FALL_RUN)
    if fall_chunk is None and halt_chunk is None:
        reading = "Valid baseline, no aDN fall, no body halt"
    elif fall_chunk is not None and halt_chunk is None:
        reading = "Valid baseline, aDN fall, no body halt"
    elif halt_chunk is not None and fall_chunk is None:
        reading = "Valid baseline, body halt, no aDN fall"
    elif fall_chunk < halt_chunk:
        if halt_chunk - fall_chunk <= MAX_LAG_CHUNKS:
            reading = "aDN fall precedes body halt"
        else:
            reading = ("aDN fall precedes body halt by more than the "
                       "lag bound")
    else:
        # Halt at or before the fall: coincident indices count as
        # body-first, because a halt at chunk k cannot be brain-caused
        # by brain chunk k (the command driving body chunk k is decoded
        # from brain chunk k, and the body needs about 0.2 s of zero
        # command to stop).
        reading = "Body halt precedes or coincides with aDN fall"
    lag = (halt_chunk - fall_chunk
           if fall_chunk is not None and halt_chunk is not None else None)
    return {"reading": reading, "contact_chunk": contact_chunk,
            "baseline_hz": baseline, "baseline_valid": True,
            "fall_chunk": fall_chunk, "halt_chunk": halt_chunk,
            "lag_chunks": lag}


def halt_summary(readings):
    """Counts of arm (a) episodes under each of the eight readings,
    with Wilson 95% CIs for the proportions over all episodes, the
    majority reading over contacting episodes when one holds it, and
    the precedes fraction over contacting episodes with a valid
    baseline, checked against the false-fall upper bound of 0.059: if
    it does not exceed that bound the result is consistent with chance
    falls, not evidence of ordering."""
    counts = {name: 0 for name in HALT_READINGS}
    for h in readings:
        counts[h["reading"]] += 1
    n_total = len(readings)
    n_contact = sum(1 for h in readings if h["contact_chunk"] is not None)
    n_valid = sum(1 for h in readings if h["baseline_valid"])
    n_precedes = counts["aDN fall precedes body halt"]
    precedes_fraction = (n_precedes / n_valid) if n_valid else None
    majority = None
    if n_contact:
        for name in HALT_READINGS:
            if counts[name] > n_contact / 2:
                majority = name
                break
    cis = {name: wilson_ci(counts[name], n_total) if n_total else (None, None)
           for name in HALT_READINGS}
    return {
        "counts": counts,
        "n_total": n_total,
        "n_contact": n_contact,
        "n_contact_valid_baseline": n_valid,
        "majority_reading": majority,
        "wilson_ci_95": cis,
        "precedes_count": n_precedes,
        "precedes_fraction": precedes_fraction,
        "precedes_consistent_with_chance":
            bool(precedes_fraction is not None
                 and precedes_fraction <= FALSE_FALL_UPPER),
    }


def wilson_ci(k, n, z=1.96):
    """Wilson 95% CI for a proportion k/n. (0, 0) has no interval."""
    if n == 0:
        return (None, None)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))

# ---------------------------------------------------------------- inference
def _boot_rng(member_index):
    """One bootstrap stream per family member, spawned in family order
    from the single declared bootstrap seed 20261137."""
    return np.random.default_rng(
        np.random.SeedSequence(BOOT_SEED).spawn(len(FAMILY_ORDER))
        [member_index])


def bootstrap_ci_paired(x, y, member_index, b=B_BOOT, level=95.0):
    """Percentile bootstrap CI for mean(x - y) over seed pairs."""
    d = np.asarray(x, float) - np.asarray(y, float)
    rng = _boot_rng(member_index)
    idx = rng.integers(0, len(d), size=(b, len(d)))
    means = d[idx].mean(axis=1)
    tail = (100.0 - level) / 2.0
    lo, hi = np.percentile(means, [tail, 100.0 - tail])
    return float(np.mean(d)), float(lo), float(hi)


def bootstrap_ci_values(vals, member_index, b=B_BOOT, level=95.0):
    """Percentile bootstrap CI for the mean of one set of values."""
    vals = np.asarray(vals, float)
    rng = _boot_rng(member_index)
    idx = rng.integers(0, len(vals), size=(b, len(vals)))
    means = vals[idx].mean(axis=1)
    tail = (100.0 - level) / 2.0
    lo, hi = np.percentile(means, [tail, 100.0 - tail])
    return float(np.mean(vals)), float(lo), float(hi)


def sign_flip_pvalue(diffs, perm_seed, b=B_PERM):
    """Two-sided sign-flip permutation p-value for paired differences
    (statistic: mean of the differences). Each permutation assigns each
    difference a random sign, independently, and recomputes the mean.
    p = (1 + #{|T*| >= |Tobs|}) / (B + 1)."""
    d = np.asarray(diffs, float)
    if np.all(d == 0):
        return 1.0
    tobs = abs(float(np.mean(d)))
    rng = np.random.default_rng(perm_seed)
    signs = rng.choice([-1.0, 1.0], size=(b, len(d)))
    stats = np.abs(signs @ d / len(d))
    return float((1 + int(np.sum(stats >= tobs))) / (b + 1))


def holm_adjust(pvals):
    """Holm adjusted p-values, in the input order (m = len(pvals))."""
    p = np.asarray(pvals, float)
    order = np.argsort(p)
    m = len(p)
    adj_sorted = np.maximum.accumulate((m - np.arange(m)) * p[order])
    adj = np.empty(m)
    adj[order] = np.minimum(adj_sorted, 1.0)
    return adj


def tost_equivalent(ci90, bound):
    """True when the 90% CI lies entirely within [-bound, +bound]."""
    lo, hi = ci90
    return bool(lo >= -bound and hi <= bound)


def lesion_contrasts(lesion_by_seed, controls_by_seed):
    """Seed-level contrasts for the lesion comparison: within each seed,
    the L-aDN endpoint minus the mean of the five matched-control
    endpoints. Returns the contrasts and the per-control-set mean
    differences, so a pooled difference that reverses against a
    majority of individual sets can be reported as set-dependent."""
    seeds = sorted(lesion_by_seed)
    contrasts = [lesion_by_seed[s] - float(np.mean(controls_by_seed[s]))
                 for s in seeds]
    n_sets = len(controls_by_seed[seeds[0]])
    per_set = [float(np.mean([lesion_by_seed[s] - controls_by_seed[s][j]
                              for s in seeds]))
               for j in range(n_sets)]
    pooled = float(np.mean(contrasts))
    signs = [1 if v > 0 else -1 if v < 0 else 0 for v in per_set]
    majority_sign = 1 if sum(1 for s in signs if s > 0) > len(signs) / 2 \
        else -1 if sum(1 for s in signs if s < 0) > len(signs) / 2 else 0
    pooled_sign = 1 if pooled > 0 else -1 if pooled < 0 else 0
    set_dependent = bool(majority_sign != 0 and pooled_sign != 0
                         and majority_sign != pooled_sign)
    return {"contrasts": contrasts, "per_set_mean_diffs": per_set,
            "pooled_mean": pooled, "set_dependent": set_dependent}


def _analyse_member(x, y, perm_seed, member_index, tost_ref_mean):
    """One family member: paired difference, bootstrap 95% and 90%
    CIs, sign-flip p-value, TOST bound (+/-25% of the reference mean)
    and the equivalence verdict on the 90% CI."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    mean_diff, lo95, hi95 = bootstrap_ci_paired(x, y, member_index,
                                                level=95.0)
    _, lo90, hi90 = bootstrap_ci_paired(x, y, member_index, level=90.0)
    p = sign_flip_pvalue(x - y, perm_seed)
    bound = 0.25 * abs(float(tost_ref_mean))
    return {"mean_diff": mean_diff, "ci95": (lo95, hi95),
            "ci90": (lo90, hi90), "p": p, "holm_p": None,
            "tost_bound": bound,
            "tost_equivalent": tost_equivalent((lo90, hi90), bound)}


def analyse_family(arm_a, arm_b, arm_c, lesion=None, controls=None,
                   intact=None, lesion_members=True):
    """The section 7 confirmatory family over paired seeds.

    arm_a, arm_b, arm_c: {seed: endpoints} for the characterisation
    arms. lesion: {seed: endpoints} for L-aDN; controls: {seed: [five
    endpoints]} for C-aDN-1 to 5; intact: {seed: endpoints} for INT.
    With lesion_members True the family has six members; with False
    (no lesion members run) it has the four arm members alone, with
    Holm thresholds over four. Returns per-member results with Holm
    adjusted p-values, plus the section 8.2 and 8.4 readings.
    """
    def paired_vals(eps_a, eps_b, key):
        seeds = sorted(set(eps_a) & set(eps_b))
        return ([eps_a[s][key] for s in seeds],
                [eps_b[s][key] for s in seeds], seeds)

    members = {}
    for name, key in (("ac_velocity", "mean_forward_velocity_mm_s"),
                      ("ac_distance", "distance_travelled_mm")):
        x, y, seeds = paired_vals(arm_a, arm_c, key)
        ref = float(np.mean([arm_a[s][key] for s in seeds]))
        members[name] = _analyse_member(
            x, y, PERM_SEEDS[name], FAMILY_ORDER.index(name), ref)
    for name, key in (("ab_velocity", "mean_forward_velocity_mm_s"),
                      ("ab_distance", "distance_travelled_mm")):
        x, y, seeds = paired_vals(arm_a, arm_b, key)
        ref = float(np.mean([arm_a[s][key] for s in seeds]))
        members[name] = _analyse_member(
            x, y, PERM_SEEDS[name], FAMILY_ORDER.index(name), ref)
    if lesion_members:
        if lesion is None or controls is None or intact is None:
            raise ValueError("lesion members need lesion, controls and "
                             "intact endpoint sets")
        for name, key in (("lesion_velocity", "mean_forward_velocity_mm_s"),
                          ("lesion_distance", "distance_travelled_mm")):
            seeds = sorted(set(lesion) & set(controls) & set(intact))
            lc = lesion_contrasts(
                {s: lesion[s][key] for s in seeds},
                {s: [c[key] for c in controls[s]] for s in seeds})
            zeros = [0.0] * len(seeds)
            ref = float(np.mean([intact[s][key] for s in seeds]))
            res = _analyse_member(lc["contrasts"], zeros,
                                  PERM_SEEDS[name],
                                  FAMILY_ORDER.index(name), ref)
            res["per_set_mean_diffs"] = lc["per_set_mean_diffs"]
            res["set_dependent"] = lc["set_dependent"]
            members[name] = res
    order = [m for m in FAMILY_ORDER if m in members]
    adj = holm_adjust([members[m]["p"] for m in order])
    for m, a in zip(order, adj):
        members[m]["holm_p"] = float(a)
    return {"members": members, "family": order,
            "readings": _family_readings(members, arm_a)}


def _claimed(member):
    """A separation claim: Holm-adjusted p below 0.05 with the 95% CI
    excluding 0 in the claimed direction (for the arm members the
    direction is arm (a) above the other arm)."""
    lo, hi = member["ci95"]
    return bool(member["holm_p"] is not None and member["holm_p"] < 0.05
                and lo > 0)


def _family_readings(members, arm_a):
    """Section 8.2 and 8.4 readings from the family results."""
    ab_both_claimed = _claimed(members["ab_velocity"]) and \
        _claimed(members["ab_distance"])
    ab_both_equiv = members["ab_velocity"]["tost_equivalent"] and \
        members["ab_distance"]["tost_equivalent"]
    if ab_both_claimed:
        ab = "Own-history advantage demonstrated"
    elif ab_both_equiv:
        ab = "Own-history advantage not demonstrated"
    else:
        ab = ("the closed-vs-open comparison is inconclusive at the "
              "registered precision")
    ac_both_claimed = _claimed(members["ac_velocity"]) and \
        _claimed(members["ac_distance"])
    ac_both_equiv = members["ac_velocity"]["tost_equivalent"] and \
        members["ac_distance"]["tost_equivalent"]
    if ac_both_claimed:
        ac = "Arm (a) differs from the no-drive control"
    elif ac_both_equiv:
        ac = "Arm (a) equivalent to the no-drive control"
    else:
        ac = ("the closed-vs-no-drive comparison is inconclusive at "
              "the registered precision")
    out = {"ab": ab, "ac": ac,
           "sustained_walking": sustained_walking(arm_a)}
    if "lesion_velocity" in members:
        def lesion_claimed(member):
            lo, hi = member["ci95"]
            return bool(member["holm_p"] is not None
                        and member["holm_p"] < 0.05
                        and (lo > 0 or hi < 0))
        les_claimed = lesion_claimed(members["lesion_velocity"]) or \
            lesion_claimed(members["lesion_distance"])
        les_equiv = members["lesion_velocity"]["tost_equivalent"] and \
            members["lesion_distance"]["tost_equivalent"]
        if les_claimed:
            les = ("E-Pathway (walking, selected aDN1 + aDN2-left "
                   "output set)")
        elif les_equiv:
            les = "No pathway-specific effect demonstrated"
        else:
            les = "Inconclusive at the registered precision"
        out["lesion"] = les
        out["lesion_set_dependent"] = (
            members["lesion_velocity"]["set_dependent"]
            or members["lesion_distance"]["set_dependent"])
    return out


# ------------------------------------------------------------ anchor, rules
def anchor_check(first5):
    """Section 8.1 anchor: arm (a)'s first 5 episodes (seeds 8000-8004).
    Passes if and only if the mean forward velocity over chunks 10-19
    across those 5 episodes lies within +/-25% of 12.7 mm/s (9.5 to
    15.9 mm/s) and at least 4 of the 5 episodes show walking (mean
    travel in chunks 10-19 above 0.5 mm per chunk). A mean that passes
    the band but differs from 12.7 by more than 2 mm/s is flagged as a
    discrepancy: reported, not a STOP."""
    mean_vel = float(np.mean([e["mean_forward_velocity_10_19_mm_s"]
                              for e in first5]))
    walking_n = sum(1 for e in first5 if e["walking"])
    lo = ANCHOR_REF_MM_S * (1 - ANCHOR_BAND)
    hi = ANCHOR_REF_MM_S * (1 + ANCHOR_BAND)
    in_band = lo <= mean_vel <= hi
    passed = bool(in_band and walking_n >= 4)
    return {"mean_velocity_10_19_mm_s": mean_vel,
            "band_mm_s": (lo, hi), "walking_episodes": walking_n,
            "passed": passed,
            "discrepancy": bool(passed
                                and abs(mean_vel - ANCHOR_REF_MM_S)
                                > ANCHOR_DISCREPANCY_MM_S)}


def sustained_walking(arm_a):
    """Section 6 level (2): arm (a) shows sustained walking when the
    per-episode walking rule holds in at least half of arm (a)'s valid
    episodes AND contact occurs in at least half. The denominator is
    arm (a)'s valid episodes in both cases."""
    eps = list(arm_a.values()) if isinstance(arm_a, dict) else list(arm_a)
    n = len(eps)
    if n == 0:
        return {"sustained": False, "walking_fraction": None,
                "contact_fraction": None, "n": 0}
    walking_frac = sum(1 for e in eps if e["walking"]) / n
    contact_frac = sum(1 for e in eps if e["contact"]) / n
    return {"sustained": bool(walking_frac >= 0.5 and contact_frac >= 0.5),
            "walking_fraction": walking_frac,
            "contact_fraction": contact_frac, "n": n}


def precision_projection(arm_a_values):
    """Section 7 precision projection, from arm (a)'s across-seed
    variance s squared of the primary endpoints, with the intact mean
    taken as arm (a)'s mean. The contrast variance is 1.2 times s
    squared (rho = 0, the conservative case); the projected 95% CI
    half-width at N is 1.96 times sqrt(1.2 s squared / N). N is raised
    in steps of 5 to a maximum of 30 until the target (15% of the
    intact mean) is met on the worse of the two endpoints. Returns the
    per-endpoint table and the recommended N, or None when even N = 30
    cannot meet the target."""
    table = {}
    for key, vals in arm_a_values.items():
        vals = np.asarray(vals, float)
        mean = float(np.mean(vals))
        s2 = float(np.var(vals, ddof=1)) if len(vals) > 1 else 0.0
        target = 0.15 * abs(mean)
        hw = {n: 1.96 * math.sqrt(1.2 * s2 / n) for n in (20, 25, 30)}
        table[key] = {"mean": mean, "s2": s2, "target": target,
                      "half_width": hw}
    recommended = None
    for n in (20, 25, 30):
        if all(table[k]["half_width"][n] <= table[k]["target"]
               for k in table):
            recommended = n
            break
    return {"per_endpoint": table, "recommended_n": recommended,
            "meets_at_20": recommended == 20}


def p7_check(intact_commands, lesion_commands):
    """Premise check P7: mean decoded command over chunks 0-19, intact
    vs L-aDN runs at the same seeds. Passes if and only if the means
    differ by more than 25% of the intact mean command. The criterion
    is on the decoded command, not on the pooled rate alone."""
    intact_mean = float(np.mean(intact_commands))
    lesion_mean = float(np.mean(lesion_commands))
    diff = abs(lesion_mean - intact_mean)
    threshold = 0.25 * abs(intact_mean)
    return {"intact_mean_command": intact_mean,
            "lesion_mean_command": lesion_mean,
            "abs_diff": diff, "threshold": threshold,
            "passed": bool(diff > threshold)}


# ------------------------------------------------- run order and pairing
def derangement(s):
    """Section 5 derangement: arm (b) episode for seed s replays the
    schedule of arm (a) episode pi(s), pi the cyclic shift by one
    seed. No fixed points; each schedule is used exactly once."""
    if s < 8000 or s > 8019:
        raise ValueError("derangement is defined on seeds 8000-8019")
    return 8000 + ((s - 8000 + 1) % 20)


def apply_invalid_rule(a_invalid_seeds):
    """Section 5 INVALID handling. If arm (a) episode s is INVALID, its
    arm (c) partner at the same seed is also INVALID, and arm (b)
    episode s-1 loses its schedule (with wraparound: a_8000 INVALID
    removes b_8019), with no schedule substituted."""
    invalid = set(a_invalid_seeds)
    drop_b = {8000 + ((s - 8000 - 1) % 20) for s in invalid}
    return {"drop_a": sorted(invalid), "drop_c": sorted(invalid),
            "drop_b": sorted(drop_b)}

# ---------------------------------------------------------------- self-test
def _fake_episode(seed, n=100, travel=None, adn1=None, adn2=None,
                  contact_chunks=(), heading=0.0, leg_mode="tripod"):
    """A synthetic episode record with known endpoint values. travel is
    mm per chunk, adn1/adn2 are spike counts per chunk, contact_chunks
    are the chunks with the food-contact event ON, heading is a scalar
    or a per-chunk list, leg_mode picks the leg-flag pattern."""
    travel = [1.27] * n if travel is None else list(travel)
    adn1 = [2] * n if adn1 is None else list(adn1)
    adn2 = [2] * n if adn2 is None else list(adn2)
    headings = [heading] * n if isinstance(heading, (int, float)) \
        else list(heading)
    x = 0.0
    body, brain, prev_flags = [], [], None
    for k in range(n):
        x += travel[k]
        if leg_mode == "tripod":
            on = TRIPOD_A_ON if k % 2 == 0 else TRIPOD_B_ON
            flags = tuple(i in on for i in range(6))
        elif leg_mode == "all_on":
            flags = (True,) * 6
        else:
            flags = (False,) * 6
        trans = 0 if prev_flags is None else sum(
            1 for a, b in zip(flags, prev_flags) if a != b)
        prev_flags = flags
        body.append({"chunk": k, "thorax_xyz_mm": [x, 0.0, 1.0],
                     "thorax_heading_rad": headings[k],
                     "leg_contact_flags": list(flags),
                     "travel_mm": travel[k],
                     "food_contact_at_chunk_end": k in contact_chunks,
                     "contact_transitions": trans})
        brain.append({"chunk": k,
                      "counts": {"adn1": adn1[k], "adn2_left": adn2[k]}})
    return {"body": body, "brain": brain, "manifest": {}, "seed": seed}


def _fake_eps(key_values):
    """{seed: {endpoint key: value}} for family-level checks."""
    return {s: dict(v) for s, v in key_values.items()}


def self_test(repo_root=None):
    """Verify every endpoint, every one of the eight halt readings, and
    the inference on synthetic records with known values, plus the
    loaders on real records when repo_root holds them. Returns True.
    Prints one line per check and a final PASS line with the count."""
    checks = []

    def check(cond, label):
        assert cond, label
        checks.append(label)
        print("ok - " + label)

    # --- endpoints on a steady walking episode, contact at chunk 25 --
    contact = set(range(25, 100))
    ep = _fake_episode(8000, contact_chunks=contact)
    r = endpoints(ep)
    check(abs(r["mean_forward_velocity_mm_s"] - 12.7) < 1e-9,
          "endpoint 1: mean forward velocity over chunks 4-99 is 12.7 mm/s")
    check(abs(r["distance_travelled_mm"] - 127.0) < 1e-9,
          "endpoint 2: distance travelled is 127.0 mm")
    check(abs(r["adn_pooled_rate_mean_hz"] - 40.0) < 1e-9
          and abs(r["adn1_rate_mean_hz"] - 20.0) < 1e-9
          and abs(r["adn2_left_rate_mean_hz"] - 20.0) < 1e-9,
          "endpoint 3: pooled aDN 40 Hz, aDN1 20 Hz, aDN2-left 20 Hz")
    check(abs(r["mean_abs_yaw_rate_rad_s"] - 0.0) < 1e-12,
          "endpoint 4: yaw rate is 0 on a constant heading")
    check(r["contact"] is True and r["contact_chunk"] == 25,
          "endpoint 6: contact occurs at chunk 25")
    check(r["halt_chunk"] is None and r["no_halt"] is True
          and r["halt_latency_chunks"] is None,
          "endpoint 5: contact with no halt inside the episode is no-halt")
    check(abs(r["tripod_index"] - 1.0) < 1e-12
          and r["tripod_walking_chunks"] == 100,
          "endpoint 7: tripod index 1.0 over 100 walking chunks")
    check(r["walking"] is True
          and abs(r["mean_travel_10_19_mm"] - 1.27) < 1e-9,
          "walking rule: mean travel over chunks 10-19 is 1.27 mm")
    check(r["missing_fields"] == [],
          "no fields missing on a complete 7b record")
    # yaw rate on a turning heading: 0.01 rad per chunk is 0.1 rad/s
    ep_yaw = _fake_episode(8001, heading=[0.01 * k for k in range(100)],
                           contact_chunks=contact)
    check(abs(endpoints(ep_yaw)["mean_abs_yaw_rate_rad_s"] - 0.1) < 1e-9,
          "endpoint 4: yaw rate 0.1 rad/s on a 0.01 rad per chunk turn")
    # tripod index 0 when the pattern never matches a tripod
    ep_all = _fake_episode(8002, leg_mode="all_on",
                           contact_chunks=contact)
    check(endpoints(ep_all)["tripod_index"] == 0.0,
          "endpoint 7: tripod index 0.0 when no chunk matches a tripod")
    # halt latency: speed falls at chunk 30, contact at 25
    slow = [1.27] * 30 + [0.03] * 70
    ep_halt = _fake_episode(8003, travel=slow, contact_chunks=contact)
    rh = endpoints(ep_halt)
    check(rh["halt_chunk"] == 30 and rh["halt_latency_chunks"] == 5
          and abs(rh["halt_latency_s"] - 0.5) < 1e-12,
          "endpoint 5: halt latency 5 chunks (0.5 s) from contact at 25")
    # a one-chunk dip below 0.5 mm/s does not make a halt
    dip = [1.27] * 40 + [0.03] + [1.27] * 59
    check(endpoints(_fake_episode(8004, travel=dip,
                                  contact_chunks=contact))["halt_chunk"]
          is None,
          "endpoint 5: a single slow chunk is not a halt")

    # --- the eight halt readings --------------------------------------
    def reading_for(**kw):
        return halt_reading(kw.pop("ep"),
                            kw.pop("ep_endpoints", None))["reading"]

    base = {"contact_chunks": contact}
    check(reading_for(ep=_fake_episode(8010, contact_chunks=set()))
          == "No contact",
          "halt reading 1: No contact")
    check(reading_for(ep=_fake_episode(8011, contact_chunks=set(range(10, 100))))
          == "Contact, no valid baseline",
          "halt reading 2a: contact before chunk 14 has no valid baseline")
    low = _fake_episode(8012, adn1=[1] * 100, adn2=[0] * 100,
                        contact_chunks=contact)
    check(reading_for(ep=low) == "Contact, no valid baseline",
          "halt reading 2b: baseline 10 Hz has no valid baseline")
    high = _fake_episode(8013, adn1=[3] * 100, adn2=[2] * 100,
                         contact_chunks=contact)
    check(reading_for(ep=high) == "Contact, no valid baseline",
          "halt reading 2c: baseline 50 Hz has no valid baseline")
    check(reading_for(ep=ep)
          == "Valid baseline, no aDN fall, no body halt",
          "halt reading 3: valid baseline, no fall, no halt")
    # fall at 27 (rates 0 from 27), speed steady: fall, no halt
    fall_rates = [2] * 27 + [0] * 73
    ep_fall = _fake_episode(8014, adn1=fall_rates, adn2=fall_rates,
                            contact_chunks=contact)
    check(reading_for(ep=ep_fall)
          == "Valid baseline, aDN fall, no body halt",
          "halt reading 4: aDN fall with no body halt")
    # halt at 30, rates steady: halt, no fall
    check(reading_for(ep=ep_halt)
          == "Valid baseline, body halt, no aDN fall",
          "halt reading 5: body halt with no aDN fall")
    # fall at 27, halt at 30, lag 3: precedes
    ep_pre = _fake_episode(8015, travel=slow, adn1=fall_rates,
                           adn2=fall_rates, contact_chunks=contact)
    h_pre = halt_reading(ep_pre)
    check(h_pre["reading"] == "aDN fall precedes body halt"
          and h_pre["fall_chunk"] == 27 and h_pre["halt_chunk"] == 30
          and h_pre["lag_chunks"] == 3
          and abs(h_pre["baseline_hz"] - 40.0) < 1e-9,
          "halt reading 6: fall at 27 precedes halt at 30 within the lag bound")
    # fall at 27, halt at 33, lag 6: precedes by more than the lag bound
    slow33 = [1.27] * 33 + [0.03] * 67
    ep_lag = _fake_episode(8016, travel=slow33, adn1=fall_rates,
                           adn2=fall_rates, contact_chunks=contact)
    check(reading_for(ep=ep_lag)
          == "aDN fall precedes body halt by more than the lag bound",
          "halt reading 7: fall at 27, halt at 33, lag 6 exceeds the bound")
    # halt at 27, fall at 30: body first
    slow27 = [1.27] * 27 + [0.03] * 73
    fall30 = [2] * 30 + [0] * 70
    ep_body = _fake_episode(8017, travel=slow27, adn1=fall30,
                            adn2=fall30, contact_chunks=contact)
    check(reading_for(ep=ep_body)
          == "Body halt precedes or coincides with aDN fall",
          "halt reading 8a: halt at 27 before fall at 30 is body-first")
    # coincident fall and halt at 28: body-first by the chunk rule
    slow28 = [1.27] * 28 + [0.03] * 72
    fall28 = [2] * 28 + [0] * 72
    ep_co = _fake_episode(8018, travel=slow28, adn1=fall28,
                          adn2=fall28, contact_chunks=contact)
    check(reading_for(ep=ep_co)
          == "Body halt precedes or coincides with aDN fall",
          "halt reading 8b: coincident fall and halt at 28 count as body-first")
    # a two-chunk dip below half baseline is not a fall (needs three)
    blip = [2] * 27 + [0, 0] + [2] * 71
    ep_blip = _fake_episode(8019, adn1=blip, adn2=blip,
                            contact_chunks=contact)
    check(halt_reading(ep_blip)["fall_chunk"] is None,
          "fall detector: a two-chunk dip below threshold is not a fall")
    # baseline exactly 20 Hz and exactly 40 Hz are both valid
    ep20 = _fake_episode(8020, adn1=[1] * 100, adn2=[1] * 100,
                         contact_chunks=contact)
    check(halt_reading(ep20)["baseline_valid"] is True
          and abs(halt_reading(ep20)["baseline_hz"] - 20.0) < 1e-9,
          "valid-baseline rule: a 20 Hz baseline is valid")
    check(halt_reading(ep)["baseline_valid"] is True,
          "valid-baseline rule: a 40 Hz baseline is valid")
    # halt summary over one episode of each reading
    all_eps = [_fake_episode(8030, contact_chunks=set()),
               _fake_episode(8031, contact_chunks=set(range(10, 100))),
               ep, ep_fall, ep_halt, ep_pre, ep_lag, ep_body]
    summ = halt_summary([halt_reading(e) for e in all_eps])
    check(summ["counts"]["No contact"] == 1
          and summ["counts"]["aDN fall precedes body halt"] == 1
          and summ["n_total"] == 8 and summ["n_contact"] == 7
          and summ["n_contact_valid_baseline"] == 6
          and summ["majority_reading"] is None,
          "halt summary: counts over the eight readings, no majority")
    check(abs(summ["precedes_fraction"] - 1 / 6) < 1e-9
          and summ["precedes_consistent_with_chance"] is False,
          "halt summary: precedes fraction 1/6 exceeds the 0.059 bound")
    check(abs(wilson_ci(0, 61)[1] - 0.0592) < 0.001
          and wilson_ci(0, 61)[0] == 0.0,
          "Wilson CI: 0 of 61 has upper bound about 0.059")

    # --- inference cores ----------------------------------------------
    check(sign_flip_pvalue([0.0] * 20, 8801) == 1.0,
          "sign-flip: identical values give p = 1.0")
    check(sign_flip_pvalue([1.0] * 20, 8801) <= 0.001,
          "sign-flip: a separated difference gives a small p")
    adj = holm_adjust([0.01, 0.04, 0.03])
    check(np.allclose(adj, [0.03, 0.06, 0.06]),
          "Holm: adjusted p-values match the known example")
    m, lo, hi = bootstrap_ci_paired([2.0] * 20, [1.0] * 20, 0)
    check(m == 1.0 and lo == 1.0 and hi == 1.0,
          "bootstrap: a constant difference gives a point CI")
    check(tost_equivalent((-1.0, 1.0), 3.175) is True
          and tost_equivalent((-4.0, 1.0), 3.175) is False,
          "TOST: a 90% CI inside +/-25% of 12.7 is equivalent, outside is not")
    check(derangement(8000) == 8001 and derangement(8019) == 8000
          and all(derangement(s) != s for s in range(8000, 8020))
          and sorted(derangement(s) for s in range(8000, 8020))
          == list(range(8000, 8020)),
          "derangement: cyclic shift by one, no fixed points, each schedule once")
    inv = apply_invalid_rule({8005})
    check(inv["drop_a"] == [8005] and inv["drop_c"] == [8005]
          and inv["drop_b"] == [8004],
          "INVALID rule: a_8005 removes the (a, c) pair and b_8004 loses its schedule")
    check(apply_invalid_rule({8000})["drop_b"] == [8019],
          "INVALID rule: a_8000 INVALID removes b_8019 (wraparound)")
    check(p7_check([0.95] * 5, [0.60] * 5)["passed"] is True
          and p7_check([0.95] * 5, [0.90] * 5)["passed"] is False,
          "P7: a 0.35 command drop passes, a 0.05 drop fails the 25% bar")

    # --- anchor --------------------------------------------------------
    five = [endpoints(_fake_episode(8000 + i, contact_chunks=contact))
            for i in range(5)]
    anch = anchor_check(five)
    check(anch["passed"] is True and anch["discrepancy"] is False
          and abs(anch["mean_velocity_10_19_mm_s"] - 12.7) < 1e-9,
          "anchor: five episodes at 12.7 mm/s pass with no discrepancy")
    five_fast = [endpoints(_fake_episode(8000 + i,
                                         travel=[1.50] * 100,
                                         contact_chunks=contact))
                 for i in range(5)]
    anch_fast = anchor_check(five_fast)
    check(anch_fast["passed"] is True and anch_fast["discrepancy"] is True,
          "anchor: 15.0 mm/s passes the band but flags a discrepancy")
    five_slow = [endpoints(_fake_episode(8000 + i,
                                         travel=[0.50] * 100,
                                         contact_chunks=contact))
                 for i in range(5)]
    check(anchor_check(five_slow)["passed"] is False,
          "anchor: 5.0 mm/s fails the band")
    sw = sustained_walking({e["seed"]: e for e in five})
    check(sw["sustained"] is True
          and sw["walking_fraction"] == 1.0
          and sw["contact_fraction"] == 1.0,
          "sustained walking: all five walk and all five contact")

    # --- family analysis on synthetic arms -----------------------------
    seeds = list(range(8000, 8020))
    vel_a = [12.7 + 0.1 * ((i % 3) - 1) for i in range(20)]
    dist_a = [127.0 + 1.0 * ((i % 3) - 1) for i in range(20)]
    vel_b = [6.0 + 0.1 * ((i % 3) - 1) for i in range(20)]
    dist_b = [60.0 + 1.0 * ((i % 3) - 1) for i in range(20)]
    vel_c = [0.1] * 20
    dist_c = [1.0] * 20
    arm_a = _fake_eps({s: {"mean_forward_velocity_mm_s": vel_a[i],
                           "distance_travelled_mm": dist_a[i],
                           "walking": True, "contact": True}
                       for i, s in enumerate(seeds)})
    arm_b = _fake_eps({s: {"mean_forward_velocity_mm_s": vel_b[i],
                           "distance_travelled_mm": dist_b[i],
                           "walking": True, "contact": True}
                       for i, s in enumerate(seeds)})
    arm_c = _fake_eps({s: {"mean_forward_velocity_mm_s": vel_c[i],
                           "distance_travelled_mm": dist_c[i],
                           "walking": False, "contact": False}
                       for i, s in enumerate(seeds)})
    lesion = _fake_eps({s: {"mean_forward_velocity_mm_s": 6.0,
                            "distance_travelled_mm": 60.0}
                        for s in range(8100, 8120)})
    controls = {s: [{"mean_forward_velocity_mm_s": 12.0,
                     "distance_travelled_mm": 120.0} for _ in range(5)]
                for s in range(8100, 8120)}
    intact = _fake_eps({s: {"mean_forward_velocity_mm_s": 12.7,
                            "distance_travelled_mm": 127.0}
                        for s in range(8100, 8120)})
    fam = analyse_family(arm_a, arm_b, arm_c, lesion=lesion,
                         controls=controls, intact=intact)
    check(len(fam["family"]) == 6
          and fam["members"]["ab_velocity"]["holm_p"] < 0.05
          and fam["members"]["ab_distance"]["holm_p"] < 0.05,
          "family: six members, both (a) vs (b) members claimed under Holm")
    check(fam["readings"]["ab"] == "Own-history advantage demonstrated",
          "reading 8.2: separated (a) vs (b) reads own-history advantage demonstrated")
    check(fam["readings"]["ac"] == "Arm (a) differs from the no-drive control",
          "reading 8.2: separated (a) vs (c) reads differs from the no-drive control")
    check(fam["readings"]["lesion"].startswith("E-Pathway"),
          "reading 8.4: separated lesion reads E-Pathway for walking")
    fam4 = analyse_family(arm_a, arm_b, arm_c, lesion_members=False)
    check(len(fam4["family"]) == 4 and "lesion" not in fam4["readings"],
          "family: four members and no lesion reading when no lesion members run")
    # equivalence case: arm (b) within 1% of arm (a) on both endpoints,
    # with seed-level noise so the small gap is not also significant
    arm_b_eq = _fake_eps({s: {"mean_forward_velocity_mm_s":
                              vel_a[i] * 0.99 + (0.5 if i % 2 else -0.5),
                              "distance_travelled_mm":
                              dist_a[i] * 0.99 + (5.0 if i % 2 else -5.0),
                              "walking": True, "contact": True}
                          for i, s in enumerate(seeds)})
    fam_eq = analyse_family(arm_a, arm_b_eq, arm_c, lesion_members=False)
    check(fam_eq["readings"]["ab"] == "Own-history advantage not demonstrated",
          "reading 8.2: equivalent (a) vs (b) reads own-history advantage not demonstrated")
    # lesion set-dependence: pooled contrast positive, majority of sets negative
    lc = lesion_contrasts({s: 10.0 for s in range(20)},
                          {s: [12.0, 12.0, 12.0, 12.0, 0.0]
                           for s in range(20)})
    check(lc["set_dependent"] is True,
          "lesion contrasts: pooled sign against a majority of sets is set-dependent")
    lc2 = lesion_contrasts({s: 6.0 for s in range(20)},
                           {s: [12.0] * 5 for s in range(20)})
    check(lc2["set_dependent"] is False
          and abs(lc2["pooled_mean"] - (-6.0)) < 1e-9,
          "lesion contrasts: unanimous sets give a -6.0 pooled contrast, not set-dependent")

    # --- precision projection ------------------------------------------
    proj0 = precision_projection({"mean_forward_velocity_mm_s": [12.7] * 20,
                                  "distance_travelled_mm": [127.0] * 20})
    check(proj0["recommended_n"] == 20,
          "precision: zero variance meets the target at N = 20")
    proj_wide = precision_projection(
        {"mean_forward_velocity_mm_s": [5.0, 20.0] * 10,
         "distance_travelled_mm": [50.0, 200.0] * 10})
    check(proj_wide["recommended_n"] is None,
          "precision: wide variance cannot meet the target even at N = 30")
    proj_mid = precision_projection(
        {"mean_forward_velocity_mm_s": [10.0, 15.0] * 10,
         "distance_travelled_mm": [100.0, 150.0] * 10})
    check(proj_mid["recommended_n"] == 20,
          "precision: moderate variance meets the target at N = 20")

    # --- loaders on real records ---------------------------------------
    root = Path(repo_root) if repo_root is not None else None
    if root is not None and (root / "results" / "first_loop").exists():
        ep_long = load_episode_json(
            root / "results" / "first_loop" / "ep_long_4203.json")
        r_long = endpoints(ep_long)
        check(r_long["contact"] is False
              and r_long["contact_chunk"] is None
              and r_long["mean_abs_yaw_rate_rad_s"] is None
              and r_long["tripod_index"] is None
              and "food_contact_at_chunk_end" in r_long["missing_fields"],
              "loader: Part 2b long episode loads, with no contact, yaw or tripod")
        pooled_long = r_long["adn_pooled_rates_hz"]
        base25 = float(np.mean(pooled_long[15:25]))
        check(abs(base25 - 30.0) < 1e-9,
              "loader: long episode pseudo-contact baseline at chunk 25 is 30.0 Hz")
        check(_first_run_below(pooled_long, 0.5 * base25, 25, 3) is None,
              "loader: no false fall in the long episode from chunk 25")
        for fname, want_valid in (("ep_closed_4200.json", False),
                                  ("ep_closed_4201.json", True),
                                  ("ep_closed_4202.json", True)):
            ep_b = load_episode_json(root / "results" / "first_loop" / fname)
            pb = endpoints(ep_b)["adn_pooled_rates_hz"]
            bb = float(np.mean(pb[4:14]))
            if want_valid:
                check(_first_run_below(pb, 0.5 * bb, 14, 3) is None,
                      "loader: %s has no false fall from chunk 14" % fname)
            else:
                check(not (20.0 <= bb <= 40.0),
                      "loader: ep_closed_4200 baseline 43 Hz has no valid baseline")
        d5 = root / "results" / "closed_loop" / "characterisation" / \
            "arm_a" / "seed5100"
        if d5.exists():
            ep5 = load_episode(d5)
            r5 = endpoints(ep5)
            check(r5["food_event_field"] == "taste_event_at_chunk_end"
                  and abs(r5["adn_pooled_rate_mean_hz"] - 0.0) < 1e-9,
                  "loader: Part 5 record loads with the taste-event fallback and silent aDNs")
    else:
        print("note - loader checks skipped (no real records on disk)")

    print("analysis_7b self-test: PASS (%d checks)" % len(checks))
    return True


if __name__ == "__main__":
    import sys
    if "--self-test" in sys.argv:
        repo = Path(__file__).resolve().parents[2]
        self_test(repo_root=repo)
    else:
        print("analysis_7b.py: import for endpoints, halt measurement and "
              "inference, or run --self-test")
