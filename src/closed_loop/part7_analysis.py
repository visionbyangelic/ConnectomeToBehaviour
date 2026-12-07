"""Part 7 analysis: endpoints, registered comparisons, Holm family of nine.

Reads the frozen preregistration (docs/closed_loop_preregistration.md)
sections 6, 7, 8 and the analysis-code amendment, and computes:

- step 1: the corrected analysis code reproducing the section 6 values
  in the characterisation audit artefact, on all 100 episodes;
- the five Part 5 characterisation family members (seeds 6000-6004),
  member 4 on the registered section 6 contact duration (whole episode),
  as reconciled in the characterisation report section 9.2;
- step 2: section 6 endpoints for every Part 7 frozen (260) and refit
  (220) evaluation episode, arm="a" throughout;
- the four Part 7 lesion members (seeds 6005-6008), frozen variant,
  with TOST under section 7's rule (bounds: 25 percent of the INT
  frozen mean for the endpoint);
- the refit-variant lesion comparisons and the thresholded endpoints
  as secondary results (unadjusted CIs, no p-values);
- the full nine-member Holm adjustment in the family's fixed order;
- the frozen-vs-refit gaps, recomputed and checked against the refit
  verification report;
- materiality bands M1, M2 (analogue), M4, M7 for the INT frozen
  configuration, M3 on the characterisation arm (b) result (the
  registered arm for M3), and the precision target for the lesion members.

No conclusions are written here: conclusions wait for the panel review
of this analysis. No new episodes are run; no results file is modified.

Bootstrap convention: family-member CIs use analysis.py's helpers, whose
bootstrap streams are spawned from each member's registered permutation
seed. Per-configuration endpoint CIs use bootstrap seed 20261128, the same
seed the refit verification used. The frozen-vs-refit gap CIs also use seed
20261128, but resample each variant independently (no per-seed pairing:
the two variants run under different seeds, so index pairing is arbitrary),
so the gap CIs do not reproduce the verification report's index-paired CIs,
though the gap point estimates match it exactly. That seed is also the
rung's registered ratio bootstrap seed, reused here as an analysis seed
only, which collides with no episode stream.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

WORK = Path("/home/hatch/workspace/connectome-work/work")
REPO = Path("/home/hatch/workspace/connectome-work/repo")
sys.path.insert(0, str(REPO / "src" / "closed_loop"))
import analysis as A  # noqa: E402

CHAR_ROOT = REPO / "results/closed_loop/characterisation"
FROZEN_ROOT = REPO / "results/closed_loop/part7/frozen"
REFIT_ROOT = REPO / "results/closed_loop/part7/refit"
CAL_ROOT = REPO / "results/closed_loop/part7/refit_calibration"
AUDIT_PATH = REPO / "results/closed_loop/characterisation_analysis_audit.json"
MC_PATH = REPO / "src/closed_loop/matched_controls.json"
VERIFY_JSON = WORK / "verify_refit_results.json"

R_HI_FROZEN = 172.64875034982174
R_LO = 5.0
E_MAX = 2.1746
GAP_SEED = 20261128
CHAR_ARMS = {"a": "arm_a", "b": "arm_b", "c": "arm_c", "d": "arm_d", "e": "arm_e"}
CHAR_SEEDS = [s for s in range(5100, 5120) if s != 5103] + [5120]
CHAR_E_SEEDS = list(range(5800, 5820))
P7_CONFIGS = ["INT", "L-MN9", "L-GRN",
              "C-MN9-1", "C-MN9-2", "C-MN9-3", "C-MN9-4", "C-MN9-5",
              "C-GRN-1", "C-GRN-2", "C-GRN-3", "C-GRN-4", "C-GRN-5"]
FROZEN_SEEDS = list(range(5200, 5220))
REFIT_SEEDS = list(range(5300, 5320))
LESIONS = [("L-MN9", "C-MN9", 6005, 6006), ("L-GRN", "C-GRN", 6007, 6008)]
CONTROL_SETS = {"C-MN9": ["C-MN9-1", "C-MN9-2", "C-MN9-3", "C-MN9-4", "C-MN9-5"],
                "C-GRN": ["C-GRN-1", "C-GRN-2", "C-GRN-3", "C-GRN-4", "C-GRN-5"]}


def sha256_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ci95_values(vals, seed=GAP_SEED):
    return A.bootstrap_ci_values(vals, seed)


def bootstrap_ci_gap_independent(frozen_vals, refit_vals, seed=GAP_SEED, b=10000):
    """Percentile bootstrap 95% CI for (mean of refit) - (mean of frozen),
    resampling each variant independently. The two variants run under
    different seeds (5200-5219 vs 5300-5319), so no per-seed pairing exists
    and pairing by episode index would be arbitrary. The two streams are
    spawned children of the same seed, the same spawning style as the
    analysis.py helpers."""
    f = np.asarray(frozen_vals, float)
    r = np.asarray(refit_vals, float)
    children = np.random.SeedSequence(seed).spawn(2)
    rng_f = np.random.default_rng(children[0])
    rng_r = np.random.default_rng(children[1])
    idx_f = rng_f.integers(0, len(f), size=(b, len(f)))
    idx_r = rng_r.integers(0, len(r), size=(b, len(r)))
    diffs = r[idx_r].mean(axis=1) - f[idx_f].mean(axis=1)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return float(np.mean(r) - np.mean(f)), float(lo), float(hi)


def load_ep(path):
    return A.load_episode(path)


out = {"script": "work/part7_analysis.py",
       "analysis_py_sha256": sha256_file(REPO / "src/closed_loop/analysis.py"),
       "preregistration_sha256": sha256_file(REPO / "docs/closed_loop_preregistration.md"),
       "bootstrap_gap_seed": GAP_SEED,
       "gap_bootstrap": "independent resampling within each variant: the frozen mean and the refit mean are bootstrapped separately (10,000 resamples, seed 20261128, spawned streams) and the gap CI is the percentile interval of the difference of the resampled means; no per-seed pairing",
       "steps": {}}

# ---------------------------------------------------------------- step 0
print("step 0: code hash and self-test")
assert out["analysis_py_sha256"] == "0e2c1c7e29febe06ef2ee0e43d6727d4770f201a68c9e72b02ecda052cac97f1", \
    "analysis.py hash mismatch: " + out["analysis_py_sha256"]
A.self_test()
out["steps"]["code_check"] = {"analysis_py_sha256": out["analysis_py_sha256"],
                              "self_test": "PASS"}

# ---------------------------------------------------------------- step 1
print("step 1: characterisation recomputation against the audit")
audit = json.loads(AUDIT_PATH.read_text())
char_ep = {}  # arm -> seed -> endpoints dict
mismatches = []
for arm, dirname in CHAR_ARMS.items():
    seeds = CHAR_E_SEEDS if arm == "e" else CHAR_SEEDS
    for seed in seeds:
        ep = load_ep(CHAR_ROOT / dirname / f"seed{seed}")
        r = A.endpoints(ep, arm=arm)
        char_ep.setdefault(arm, {})[seed] = r
        a = audit["per_episode"][arm][str(seed)]
        checks = [
            ("peak_e_rad", r["peak_e_rad"], a["peak_e_rad"]),
            ("mean_e_rad", r["mean_e_rad"], a["mean_e_rad"]),
            ("mn9_left_rate_hz", r["mn9_left_rate_hz"], a["mn9_left_rate_hz"]),
            ("mn9_right_rate_hz", r["mn9_right_rate_hz"], a["mn9_right_rate_hz"]),
            ("mn9_total_rate_hz", r["mn9_total_rate_hz"], a["mn9_total_rate_hz"]),
            ("contact_onset_fraction_s6", r["contact_onset_fraction"], a["contact_onset_fraction_s6"]),
            ("contact_duration_episode_s", r["contact_duration_s"], a["contact_duration_episode_s"]),
            ("duty_cycle_s6", r["duty_cycle"], a["duty_cycle_s6"]),
            ("ignition_s6_arm_a", r["ignition_arm_a"], a["ignition_s6_arm_a"]),
            ("contact_longest_stretch_s", r["contact_longest_stretch_s"],
             a["longest_event_stretch_chunks"] * 0.1),
        ]
        for name, mine, theirs in checks:
            if mine is None or theirs is None:
                ok = mine is theirs
            else:
                ok = abs(mine - theirs) < 1e-9
            if not ok:
                mismatches.append({"arm": arm, "seed": seed, "field": name,
                                   "mine": mine, "audit": theirs})
out["steps"]["char_recompute"] = {"episodes_checked": 100,
                                  "mismatches": mismatches,
                                  "max_abs_diff_checked": "exact to <1e-9 or None-identical"}
print(f"  characterisation recomputation: {len(mismatches)} mismatches over 100 episodes")

# ---------------------------------------------------------------- step 2
print("step 2: Part 5 family members (6000-6004)")
seeds = CHAR_SEEDS
a_peak = np.array([char_ep["a"][s]["peak_e_rad"] for s in seeds])
b_peak = np.array([char_ep["b"][s]["peak_e_rad"] for s in seeds])
c_peak = np.array([char_ep["c"][s]["peak_e_rad"] for s in seeds])
a_mean = np.array([char_ep["a"][s]["mean_e_rad"] for s in seeds])
c_mean = np.array([char_ep["c"][s]["mean_e_rad"] for s in seeds])
a_contact = np.array([char_ep["a"][s]["contact_duration_s"] for s in seeds])
b_contact = np.array([char_ep["b"][s]["contact_duration_s"] for s in seeds])
b_total = np.array([char_ep["b"][s]["mn9_total_rate_hz"] for s in seeds])
d_total = np.array([char_ep["d"][s]["mn9_total_rate_hz"] for s in seeds])
b_left = np.array([char_ep["b"][s]["mn9_left_rate_hz"] for s in seeds])
d_left = np.array([char_ep["d"][s]["mn9_left_rate_hz"] for s in seeds])
b_right = np.array([char_ep["b"][s]["mn9_right_rate_hz"] for s in seeds])
d_right = np.array([char_ep["d"][s]["mn9_right_rate_hz"] for s in seeds])

fam5 = {}
m, lo, hi = A.bootstrap_ci_paired(a_peak, c_peak, 6000)
fam5["ac_peak"] = {"member": 1, "comparison": "(a) vs (c)", "endpoint": "peak_e_rad",
                   "permutation_seed": 6000, "permutations_drawn": 10000,
                   "observed_mean_difference": float(np.mean(a_peak - c_peak)),
                   "bootstrap_ci95": [m, lo, hi],
                   "extreme_count": None,
                   "p_unrounded": A.sign_flip_pvalue(a_peak - c_peak, 6000)}
m, lo, hi = A.bootstrap_ci_paired(a_mean, c_mean, 6001)
fam5["ac_mean"] = {"member": 2, "comparison": "(a) vs (c)", "endpoint": "mean_e_rad",
                   "permutation_seed": 6001, "permutations_drawn": 10000,
                   "observed_mean_difference": float(np.mean(a_mean - c_mean)),
                   "bootstrap_ci95": [m, lo, hi],
                   "extreme_count": None,
                   "p_unrounded": A.sign_flip_pvalue(a_mean - c_mean, 6001)}
m, lo, hi = A.bootstrap_ci_paired(a_peak, b_peak, 6002)
fam5["ab_peak"] = {"member": 3, "comparison": "(a) vs (b)", "endpoint": "peak_e_rad",
                   "permutation_seed": 6002, "permutations_drawn": 10000,
                   "observed_mean_difference": float(np.mean(a_peak - b_peak)),
                   "bootstrap_ci95": [m, lo, hi],
                   "extreme_count": None,
                   "p_unrounded": A.sign_flip_pvalue(a_peak - b_peak, 6002)}
m, lo, hi = A.bootstrap_ci_paired(a_contact, b_contact, 6003)
fam5["ab_contact"] = {"member": 4, "comparison": "(a) vs (b)",
                      "endpoint": "contact_duration_s (section 6 item 7, whole episode)",
                      "permutation_seed": 6003, "permutations_drawn": 10000,
                      "observed_mean_difference": float(np.mean(a_contact - b_contact)),
                      "bootstrap_ci95": [m, lo, hi],
                      "extreme_count": None,
                      "p_unrounded": A.sign_flip_pvalue(a_contact - b_contact, 6003),
                      "arm_a_mean_s": float(np.mean(a_contact)),
                      "arm_b_mean_s": float(np.mean(b_contact))}
# TOST for member 4 on the registered endpoint (audit reconciliation 9.2)
d_contact = a_contact - b_contact
_, ci90_lo, ci90_hi = A.bootstrap_ci_values(d_contact, 6003, level=90.0)
fam5["ab_contact"]["tost"] = {"bound_s": float(0.25 * np.mean(a_contact)),
                              "bound_basis": "25 percent of arm (a) mean contact duration (section 6 item 7)",
                              "ci90_s": [ci90_lo, ci90_hi],
                              "equivalent": bool(ci90_lo >= -0.25 * np.mean(a_contact)
                                                 and ci90_hi <= 0.25 * np.mean(a_contact))}
# suppression member: s_i on pooled rates; ratio CI over per-seed ratios
pairs = list(zip(b_total.tolist(), d_total.tolist()))
p_sup, mean_s = A.suppression_pvalue(pairs, 6004)
ratios = np.array([d / b if b != 0 else None for b, d in pairs], dtype=float)
rm, rlo, rhi = A.bootstrap_ci_values(ratios, 6004)
ratios_l = np.array([d / b if b != 0 else None for b, d in zip(b_left.tolist(), d_left.tolist())], dtype=float)
rlm, rllo, rlhi = A.bootstrap_ci_values(ratios_l, 6004)
ratios_r = np.array([d / b if b != 0 else None for b, d in zip(b_right.tolist(), d_right.tolist())], dtype=float)
rrm, rrlo, rrhi = A.bootstrap_ci_values(ratios_r, 6004)
fam5["suppression"] = {"member": 5, "comparison": "(d) vs (b)",
                       "endpoint": "suppression ratio (pooled MN9 rate, per-seed ratio)",
                       "permutation_seed": 6004, "permutations_drawn": 10000,
                       "statistic_mean_s": float(mean_s),
                       "p_unrounded": float(p_sup),
                       "mean_per_seed_ratio_total": {"mean": float(rm), "ci_lo": float(rlo), "ci_hi": float(rhi)},
                       "mean_ratio_left": {"mean": float(rlm), "ci_lo": float(rllo), "ci_hi": float(rlhi)},
                       "mean_ratio_right": {"mean": float(rrm), "ci_lo": float(rrlo), "ci_hi": float(rrhi)},
                       "ratio_of_condition_means": float(np.mean(d_total) / np.mean(b_total))}
# extreme counts, recomputed with the same draw sequence as the p-values
for key, diffs, seed in [("ac_peak", a_peak - c_peak, 6000),
                         ("ac_mean", a_mean - c_mean, 6001),
                         ("ab_peak", a_peak - b_peak, 6002),
                         ("ab_contact", a_contact - b_contact, 6003)]:
    d = np.asarray(diffs, float)
    tobs = abs(float(np.mean(d)))
    rng = np.random.default_rng(seed)
    signs = rng.choice([-1.0, 1.0], size=(10000, len(d)))
    stats = np.abs(signs @ d / len(d))
    fam5[key]["extreme_count"] = int(np.sum(stats >= tobs))
s_arr = np.array([A.suppression_s(d, b) for b, d in pairs], float)
tobs = abs(float(np.mean(s_arr)))
rng = np.random.default_rng(6004)
signs = rng.choice([-1.0, 1.0], size=(10000, len(s_arr)))
fam5["suppression"]["extreme_count"] = int(np.sum(np.abs(signs @ s_arr / len(s_arr)) >= tobs))
out["steps"]["family_part5"] = fam5
for k, v in fam5.items():
    print(f"  {k}: diff={v.get('observed_mean_difference', v.get('statistic_mean_s')):.4f} "
          f"p={v['p_unrounded']:.6g} extreme={v['extreme_count']}")

# ---------------------------------------------------------------- step 3
print("step 3: Part 7 endpoints (frozen 260, refit 220), arm='a'")
mc = json.loads(MC_PATH.read_text())
rhi_records = {}
for p in sorted(CAL_ROOT.glob("r_hi_*.json")):
    r = json.loads(p.read_text())
    rhi_records[r["config"]] = r
target_ids = {"L-MN9": sorted(mc["families"]["L-MN9"]["target_flywire_ids"]),
              "L-GRN": sorted(mc["families"]["L-GRN"]["target_flywire_ids"])}
for fam in ("L-MN9", "L-GRN"):
    for i, cs in enumerate(mc["families"][fam]["control_sets"], start=1):
        target_ids[f"{'C-MN9' if fam == 'L-MN9' else 'C-GRN'}-{i}"] = sorted(cs["member_flywire_ids"])

frozen_ep, refit_ep = {}, {}
structural = {"frozen": {"checked": 0, "problems": []}, "refit": {"checked": 0, "problems": []}}


def check_episode(ep, root, config, seed, expected_rhi):
    man = ep["manifest"]
    probs = []
    if man["scenario"]["seed"] != seed:
        probs.append(f"manifest seed {man['scenario']['seed']} != {seed}")
    if abs(man["configuration"]["r_hi_hz"] - expected_rhi) > 1e-12:
        probs.append(f"r_hi {man['configuration']['r_hi_hz']} != {expected_rhi}")
    if config == "INT":
        if "block_output" in man["scenario"]:
            probs.append("INT carries block_output")
    else:
        got = sorted(man["scenario"].get("block_output", []))
        if got != target_ids[config]:
            probs.append(f"block_output mismatch for {config}")
    if len(ep["body"]) != 100 or len(ep["brain"]) != 100:
        probs.append(f"log lengths body={len(ep['body'])} brain={len(ep['brain'])}")
    summ = json.loads((root / config / f"seed{seed}" / "summary.json").read_text())
    if summ.get("completed_chunks") != 100:
        probs.append(f"completed_chunks={summ.get('completed_chunks')}")
    if man.get("episode_validity") != "VALID":
        probs.append(f"validity={man.get('episode_validity')}")
    return probs


for config in P7_CONFIGS:
    for seed in FROZEN_SEEDS:
        d = FROZEN_ROOT / config / f"seed{seed}"
        ep = load_ep(d)
        r = A.endpoints(ep, arm="a")
        frozen_ep.setdefault(config, {})[seed] = r
        structural["frozen"]["checked"] += 1
        structural["frozen"]["problems"] += [
            f"frozen {config} seed {seed}: {p}" for p in
            check_episode(ep, FROZEN_ROOT, config, seed, R_HI_FROZEN)]
for config in P7_CONFIGS:
    if config in ("INT", "L-GRN"):
        # INT's refit is section 4's calibration itself (not re-run);
        # L-GRN is degenerate and ran no refit evaluation episodes.
        continue
    for seed in REFIT_SEEDS:
        d = REFIT_ROOT / config / f"seed{seed}"
        ep = load_ep(d)
        r = A.endpoints(ep, arm="a")
        refit_ep.setdefault(config, {})[seed] = r
        structural["refit"]["checked"] += 1
        structural["refit"]["problems"] += [
            f"refit {config} seed {seed}: {p}" for p in
            check_episode(ep, REFIT_ROOT, config, seed, rhi_records[config]["r_hi_hz"])]
print(f"  frozen checked {structural['frozen']['checked']}, problems: {len(structural['frozen']['problems'])}")
print(f"  refit checked {structural['refit']['checked']}, problems: {len(structural['refit']['problems'])}")
for p in structural["frozen"]["problems"][:10] + structural["refit"]["problems"][:10]:
    print("   PROBLEM:", p)
out["steps"]["part7_endpoints"] = {
    "frozen_episodes": sum(len(v) for v in frozen_ep.values()),
    "refit_episodes": sum(len(v) for v in refit_ep.values()),
    "structural_problems": structural["frozen"]["problems"] + structural["refit"]["problems"]}

# per-configuration endpoint tables (means with 95% bootstrap CIs)
def table(ep_map):
    t = {}
    for config in sorted(ep_map):
        eps = ep_map[config]
        row = {}
        for field in ("peak_e_rad", "mean_e_rad", "mn9_left_rate_hz", "mn9_right_rate_hz",
                      "mn9_total_rate_hz", "contact_duration_s", "duty_cycle"):
            vals = np.array([eps[s][field] for s in sorted(eps)], float)
            m, lo, hi = ci95_values(vals)
            row[field] = {"mean": float(m), "ci_lo": float(lo), "ci_hi": float(hi)}
        row["n_contact"] = int(sum(1 for s in eps if eps[s]["contact_onset_fraction"] is not None))
        row["n_ignition"] = int(sum(1 for s in eps if eps[s]["ignition_arm_a"]))
        onset = [eps[s]["contact_onset_fraction"] for s in eps
                 if eps[s]["contact_onset_fraction"] is not None]
        row["contact_onset_fraction_mean"] = float(np.mean(onset)) if onset else None
        row["contact_longest_stretch_s_mean"] = float(np.mean(
            [eps[s]["contact_longest_stretch_s"] for s in eps]))
        t[config] = row
    return t


frozen_table = table(frozen_ep)
refit_table = table(refit_ep)
out["steps"]["endpoint_tables"] = {"frozen": frozen_table, "refit": refit_table}
int_peak = frozen_table["INT"]["peak_e_rad"]["mean"]
int_mean = frozen_table["INT"]["mean_e_rad"]["mean"]
print(f"  INT frozen: peak E mean {int_peak:.4f}, mean E mean {int_mean:.4f}")
print(f"  TOST bounds (25% of INT frozen mean): peak {0.25 * int_peak:.4f}, mean {0.25 * int_mean:.4f}")
print(f"  code TOST_BOUNDS: {A.TOST_BOUNDS} (hardcoded; see report)")

# ---------------------------------------------------------------- step 4
print("step 4: lesion comparisons, frozen variant (Holm members 6-9)")


def stratified_label_extreme_count(lesion_by_seed, controls_by_seed, perm_seed, b=10000):
    """Count of permuted statistics at least as extreme as observed, drawn
    with the identical sequence as analysis.stratified_label_pvalue, so the
    recorded count and the p-value come from the same permutations."""
    seeds = sorted(lesion_by_seed)
    groups = [np.array([lesion_by_seed[s]] + list(controls_by_seed[s]), float)
              for s in seeds]
    tobs = abs(float(np.mean([lesion_by_seed[s] for s in seeds])
                     - np.mean([v for s in seeds for v in controls_by_seed[s]])))
    rng = np.random.default_rng(perm_seed)
    count = 0
    for _ in range(b):
        les, ctl = [], []
        for g in groups:
            perm = rng.permutation(g)
            les.append(perm[0]); ctl.extend(perm[1:])
        if abs(float(np.mean(les) - np.mean(ctl))) >= tobs:
            count += 1
    return count


fam7 = {}
for lesion, fam_prefix, seed_peak, seed_mean in LESIONS:
    ctrls = CONTROL_SETS[fam_prefix]
    for endpoint, seed in (("peak_e_rad", seed_peak), ("mean_e_rad", seed_mean)):
        les = {s: frozen_ep[lesion][s][endpoint] for s in FROZEN_SEEDS}
        ctl = {s: [frozen_ep[c][s][endpoint] for c in ctrls] for s in FROZEN_SEEDS}
        p = A.stratified_label_pvalue(les, ctl, seed)
        extreme = stratified_label_extreme_count(les, ctl, seed)
        assert abs((1 + extreme) / 10001 - float(p)) < 1e-12, \
            f"extreme count {extreme} does not reproduce p={p} for {lesion} {endpoint}"
        les_vals = np.array([les[s] for s in FROZEN_SEEDS])
        ctl_means = np.array([np.mean(ctl[s]) for s in FROZEN_SEEDS])
        diff = float(np.mean(les_vals) - np.mean([v for s in FROZEN_SEEDS for v in ctl[s]]))
        m, lo, hi = A.bootstrap_ci_paired(les_vals, ctl_means, seed)
        d = les_vals - ctl_means
        _, ci90_lo, ci90_hi = A.bootstrap_ci_values(d, seed, level=90.0)
        bound = 0.25 * (int_peak if endpoint == "peak_e_rad" else int_mean)
        per_set = {}
        reversals = 0
        for c in ctrls:
            cs_vals = np.array([frozen_ep[c][s][endpoint] for s in FROZEN_SEEDS])
            d_set = float(np.mean(les_vals) - np.mean(cs_vals))
            per_set[c] = {"mean": float(np.mean(cs_vals)), "lesion_minus_set": d_set}
            if (d_set > 0) != (diff > 0) and diff != 0 and d_set != 0:
                reversals += 1
        ci_hw = (hi - lo) / 2.0
        int_m = int_peak if endpoint == "peak_e_rad" else int_mean
        member_no = 6 if (lesion, endpoint) == ("L-MN9", "peak_e_rad") else \
            7 if (lesion, endpoint) == ("L-MN9", "mean_e_rad") else \
            8 if (lesion, endpoint) == ("L-GRN", "peak_e_rad") else 9
        key = f"{lesion.lower().replace('-', '')}_{endpoint}"
        fam7[key] = {"member": member_no,
                     "comparison": f"{lesion} vs pooled {fam_prefix} controls",
                     "endpoint": endpoint, "variant": "frozen",
                     "permutation_seed": seed, "permutations_drawn": 10000,
                     "observed_mean_difference": diff,
                     "bootstrap_ci95": [m, lo, hi],
                     "p_unrounded": float(p),
                     "extreme_count": int(extreme),
                     "lesion_mean": float(np.mean(les_vals)),
                     "pooled_control_mean": float(np.mean([v for s in FROZEN_SEEDS for v in ctl[s]])),
                     "per_set": per_set,
                     "reversals_vs_pooled_majority": reversals,
                     "set_dependent": reversals >= 3,
                     "tost": {"bound": float(bound),
                              "bound_basis": "25 percent of INT frozen mean for this endpoint",
                              "ci90": [float(ci90_lo), float(ci90_hi)],
                              "equivalent": bool(ci90_lo >= -bound and ci90_hi <= bound)},
                     "precision": {"ci_half_width": float(ci_hw),
                                   "target_15pct_int_mean": float(0.15 * int_m),
                                   "met": bool(ci_hw <= 0.15 * int_m)}}
        print(f"  {key}: diff={diff:.4f} CI95=[{lo:.4f},{hi:.4f}] p={p:.6g} "
              f"TOST equiv={fam7[key]['tost']['equivalent']} reversals={reversals}")
out["steps"]["family_part7_frozen"] = fam7

# ---------------------------------------------------------------- step 5
print("step 5: lesion comparisons, refit variant (secondary, no p-values)")
refit_comp = {}
for lesion, fam_prefix, _, _ in LESIONS:
    if lesion == "L-GRN":
        continue
    ctrls = CONTROL_SETS[fam_prefix]
    for endpoint in ("peak_e_rad", "mean_e_rad"):
        les_vals = np.array([refit_ep[lesion][s][endpoint] for s in REFIT_SEEDS])
        ctl_means = np.array([np.mean([refit_ep[c][s][endpoint] for c in ctrls]) for s in REFIT_SEEDS])
        m, lo, hi = A.bootstrap_ci_paired(les_vals, ctl_means, GAP_SEED)
        refit_comp[f"{lesion.lower().replace('-', '')}_{endpoint}"] = {
            "comparison": f"{lesion} vs pooled {fam_prefix} controls",
            "endpoint": endpoint, "variant": "refit",
            "observed_mean_difference": float(m), "bootstrap_ci95": [float(m), float(lo), float(hi)],
            "lesion_mean": float(np.mean(les_vals)),
            "pooled_control_mean": float(np.mean(
                [refit_ep[c][s][endpoint] for c in ctrls for s in REFIT_SEEDS]))}
        print(f"  refit {lesion} {endpoint}: diff={m:.4f} CI95=[{lo:.4f},{hi:.4f}]")
out["steps"]["lesion_comparisons_refit_secondary"] = refit_comp

# ---------------------------------------------------------------- step 6
print("step 6: thresholded endpoints, lesion vs pooled controls (frozen, secondary)")
thresh = {}
for lesion, fam_prefix, _, _ in LESIONS:
    ctrls = CONTROL_SETS[fam_prefix]
    for field in ("contact_duration_s", "duty_cycle", "contact_longest_stretch_s"):
        les_vals = np.array([frozen_ep[lesion][s][field] for s in FROZEN_SEEDS])
        ctl_means = np.array([np.mean([frozen_ep[c][s][field] for c in ctrls]) for s in FROZEN_SEEDS])
        m, lo, hi = A.bootstrap_ci_paired(les_vals, ctl_means, GAP_SEED)
        thresh[f"{lesion}_{field}"] = {"lesion_mean": float(np.mean(les_vals)),
                                       "pooled_control_mean": float(np.mean(
                                           [frozen_ep[c][s][field] for c in ctrls for s in FROZEN_SEEDS])),
                                       "difference": float(m), "bootstrap_ci95": [float(m), float(lo), float(hi)]}
    for name, fn in (("ignition", lambda e: 1.0 if e["ignition_arm_a"] else 0.0),
                     ("contact_occurrence", lambda e: 1.0 if e["contact_onset_fraction"] is not None else 0.0)):
        les_vals = np.array([fn(frozen_ep[lesion][s]) for s in FROZEN_SEEDS])
        ctl_means = np.array([np.mean([fn(frozen_ep[c][s]) for c in ctrls]) for s in FROZEN_SEEDS])
        m, lo, hi = A.bootstrap_ci_paired(les_vals, ctl_means, GAP_SEED)
        thresh[f"{lesion}_{name}"] = {"lesion_proportion": float(np.mean(les_vals)),
                                      "pooled_control_proportion": float(np.mean(
                                          [fn(frozen_ep[c][s]) for c in ctrls for s in FROZEN_SEEDS])),
                                      "difference": float(m), "bootstrap_ci95": [float(m), float(lo), float(hi)]}
    onset = [frozen_ep[lesion][s]["contact_onset_fraction"] for s in FROZEN_SEEDS
             if frozen_ep[lesion][s]["contact_onset_fraction"] is not None]
    onset_c = [frozen_ep[c][s]["contact_onset_fraction"] for c in ctrls for s in FROZEN_SEEDS
               if frozen_ep[c][s]["contact_onset_fraction"] is not None]
    thresh[f"{lesion}_contact_onset_fraction"] = {
        "lesion_mean_over_contact": float(np.mean(onset)) if onset else None,
        "lesion_n_contact": len(onset),
        "pooled_control_mean_over_contact": float(np.mean(onset_c)) if onset_c else None,
        "pooled_control_n_contact": len(onset_c)}
out["steps"]["thresholded_frozen_secondary"] = thresh
for k, v in thresh.items():
    print(f"  {k}: {json.dumps(v)[:160]}")

# ---------------------------------------------------------------- step 6c
print("step 6c: extension onset latency (section 6 endpoint 5)")
def onset_latency_table(ep_map):
    t = {}
    for config in sorted(ep_map):
        eps = ep_map[config]
        vals = [eps[s]["onset_latency_chunk"] for s in sorted(eps)]
        onset = [x for x in vals if x is not None]
        row = {"n_onset": len(onset), "n_no_onset": len(vals) - len(onset)}
        if onset:
            m, lo, hi = ci95_values(np.array(onset, float))
            row.update({"mean_chunks": float(m), "ci_lo": float(lo), "ci_hi": float(hi)})
        else:
            row.update({"mean_chunks": None, "ci_lo": None, "ci_hi": None})
        t[config] = row
    return t
out["steps"]["onset_latency"] = {"frozen": onset_latency_table(frozen_ep),
                                 "refit": onset_latency_table(refit_ep)}
for variant in ("frozen", "refit"):
    for config, row in out["steps"]["onset_latency"][variant].items():
        print(f"  {variant} {config}: mean={row['mean_chunks']} "
              f"CI=[{row['ci_lo']},{row['ci_hi']}] n_onset={row['n_onset']}/20 "
              f"no_onset={row['n_no_onset']}")

# ---------------------------------------------------------------- step 6d
print("step 6d: contact-onset-fraction CIs (section 6 endpoint 6)")
def onset_fraction_ci(values, seed=GAP_SEED):
    """95% percentile bootstrap CI for the mean over episodes with contact
    only; values is the list of per-episode contact_onset_fraction values
    with None (no contact) already removed."""
    vals = np.array(values, float)
    m, lo, hi = ci95_values(vals, seed)
    return {"n_contact": len(vals), "mean": float(m), "ci_lo": float(lo), "ci_hi": float(hi)}

def onset_fraction_pooled_stratum(les_by_seed, ctl_by_seed, seed=GAP_SEED, b=10000):
    """95% percentile bootstrap CIs for the pooled contact-onset-fraction
    means and their difference, resampling the 20 seed strata with
    replacement so the seed stays the independent unit. les_by_seed is the
    lesion's per-seed value (None where the lesion had no contact);
    ctl_by_seed is a list of 20 lists, one per seed, of the five matched
    controls' per-seed values (None where a control had no contact). In
    each replicate the resampled strata are kept whole: the lesion episode
    and its five matched-by-seed control episodes travel together, and
    each group's pooled mean is recomputed over contact episodes only.
    No-contact episodes stay undefined and are never treated as zero.
    The difference CI comes from the same replicates, so the bootstrap
    stays centred on the reported difference of the pooled means exactly.
    Stream spawned the same way as analysis._boot_rng. (Amendment Pass 3,
    Reviewer 3 item 10: this replaces the Pass 2 construction, which
    resampled the pooled contact episodes independently and so treated
    same-seed episodes as independent.) Every stratum holds at least two
    contact control episodes (one control set in each family has contact
    at every seed), and the L-MN9 lesion has contact at every seed, so no
    replicate has an empty group; the L-GRN lesion has no contact at any
    seed, so its difference is None."""
    les = np.array([np.nan if v is None else v for v in les_by_seed], float)
    ctl = np.array([[np.nan if v is None else v for v in s] for s in ctl_by_seed], float)
    rng = np.random.default_rng(np.random.SeedSequence(seed).spawn(1)[0])
    idx = rng.integers(0, len(les), size=(b, len(les)))
    ctl_rep = np.nanmean(ctl[idx], axis=(1, 2))
    ctl_lo, ctl_hi = np.percentile(ctl_rep, [2.5, 97.5])
    pooled = {"n_contact": int(np.sum(~np.isnan(ctl))),
              "mean": float(np.nanmean(ctl)),
              "ci_lo": float(ctl_lo), "ci_hi": float(ctl_hi)}
    if np.all(np.isnan(les)):
        return pooled, None
    les_rep = np.nanmean(les[idx], axis=1)
    diffs = les_rep - ctl_rep
    dlo, dhi = np.percentile(diffs, [2.5, 97.5])
    diff = {"mean": float(np.nanmean(les) - np.nanmean(ctl)),
            "ci_lo": float(dlo), "ci_hi": float(dhi)}
    return pooled, diff

def onset_fraction_table(ep_map):
    t = {}
    for config in sorted(ep_map):
        vals = [ep_map[config][s]["contact_onset_fraction"] for s in sorted(ep_map[config])
                if ep_map[config][s]["contact_onset_fraction"] is not None]
        if vals:
            t[config] = onset_fraction_ci(vals)
        else:
            t[config] = {"n_contact": 0, "mean": None, "ci_lo": None, "ci_hi": None}
    return t

ofc = {"frozen": onset_fraction_table(frozen_ep),
       "refit": onset_fraction_table(refit_ep),
       "pooled_frozen": {}}
for lesion, fam_prefix, _, _ in LESIONS:
    ctrls = CONTROL_SETS[fam_prefix]
    les_by_seed = [frozen_ep[lesion][s]["contact_onset_fraction"] for s in FROZEN_SEEDS]
    ctl_by_seed = [[frozen_ep[c][s]["contact_onset_fraction"] for c in ctrls] for s in FROZEN_SEEDS]
    les_vals = [v for v in les_by_seed if v is not None]
    pooled, diff = onset_fraction_pooled_stratum(les_by_seed, ctl_by_seed)
    entry = {"lesion": onset_fraction_ci(les_vals) if les_vals else
             {"n_contact": 0, "mean": None, "ci_lo": None, "ci_hi": None},
             "pooled_control": pooled,
             "difference": diff}
    ofc["pooled_frozen"][lesion] = entry
out["steps"]["onset_fraction_cis"] = ofc
for variant in ("frozen", "refit"):
    for config, row in ofc[variant].items():
        print(f"  {variant} {config}: mean={row['mean']} "
              f"CI=[{row['ci_lo']},{row['ci_hi']}] n_contact={row['n_contact']}/20")
for lesion, entry in ofc["pooled_frozen"].items():
    print(f"  pooled {lesion}: {json.dumps(entry)[:220]}")

# ---------------------------------------------------------------- step 6b
print("step 6b: INT vs each lesion and control configuration, frozen (secondary, no p-values)")
int_vs = {}
for config in P7_CONFIGS:
    if config == "INT":
        continue
    for endpoint in ("peak_e_rad", "mean_e_rad"):
        int_vals = np.array([frozen_ep["INT"][s][endpoint] for s in FROZEN_SEEDS])
        cfg_vals = np.array([frozen_ep[config][s][endpoint] for s in FROZEN_SEEDS])
        m, lo, hi = A.bootstrap_ci_paired(cfg_vals, int_vals, GAP_SEED)
        int_vs[f"{config}_{endpoint}"] = {
            "comparison": f"{config} vs INT", "endpoint": endpoint, "variant": "frozen",
            "observed_mean_difference": float(m), "bootstrap_ci95": [float(m), float(lo), float(hi)],
            "config_mean": float(np.mean(cfg_vals)), "int_mean": float(np.mean(int_vals))}
        print(f"  {config} {endpoint}: diff={m:.4f} CI95=[{lo:.4f},{hi:.4f}]")
out["steps"]["int_vs_each_config_frozen_secondary"] = int_vs

# ---------------------------------------------------------------- step 7
print("step 7: Holm over the full family of nine")
order = ["ac_peak", "ac_mean", "ab_peak", "ab_contact", "suppression",
         "lmn9_peak_e_rad", "lmn9_mean_e_rad", "lgrn_peak_e_rad", "lgrn_mean_e_rad"]
pvals = [fam5["ac_peak"]["p_unrounded"], fam5["ac_mean"]["p_unrounded"],
         fam5["ab_peak"]["p_unrounded"], fam5["ab_contact"]["p_unrounded"],
         fam5["suppression"]["p_unrounded"],
         fam7["lmn9_peak_e_rad"]["p_unrounded"], fam7["lmn9_mean_e_rad"]["p_unrounded"],
         fam7["lgrn_peak_e_rad"]["p_unrounded"], fam7["lgrn_mean_e_rad"]["p_unrounded"]]
adj = A.holm_adjust(pvals)
holm = {}
for name, p, a in zip(order, pvals, adj):
    holm[name] = {"p_unrounded": float(p), "holm_adjusted_p": float(a),
                  "claimed": bool(a < 0.05)}
    print(f"  {name}: p={p:.6g} holm={a:.6g} claimed={a < 0.05}")
out["steps"]["holm_family_of_nine"] = {"order": order, "members": holm,
                                       "family_size": 9}
fam5["ac_peak"]["holm_adjusted_p"] = float(adj[0])
fam5["ac_mean"]["holm_adjusted_p"] = float(adj[1])
fam5["ab_peak"]["holm_adjusted_p"] = float(adj[2])
fam5["ab_contact"]["holm_adjusted_p"] = float(adj[3])
fam5["suppression"]["holm_adjusted_p"] = float(adj[4])
for k, v in fam7.items():
    v["holm_adjusted_p"] = float(adj[order.index(k)])

# ---------------------------------------------------------------- step 8
print("step 8: frozen-vs-refit gaps, recomputed and checked against the refit report")
verify = json.loads(VERIFY_JSON.read_text())
comp = verify["comparison"]
gaps = {}
gap_check = {"peak_E_per_episode_exact": {}, "mean_E_100chunk_per_episode_exact": {},
             "peak_E_gap_point_estimate": {}, "peak_E_gap_ci": {},
             "mean_E_definition_note": "The refit report defines mean E over all 100 chunks; "
             "section 6 defines it over chunks 0-59. The analysis uses the section 6 "
             "definition. The two gap tables therefore differ on mean E by definition, "
             "not by discrepancy; the 100-chunk values are checked exactly below."}
for config in P7_CONFIGS:
    if config == "INT":
        gaps[config] = {"note": "INT's refit is section 4's calibration itself; no refit evaluation episodes; gap not defined"}
        continue
    if config == "L-GRN":
        gaps[config] = {"note": "degenerate: no refit evaluation episodes; gap not defined"}
        continue
    # per-episode peak E (same definition in both reports) must match exactly
    f_peak_mine = [frozen_ep[config][s]["peak_e_rad"] for s in FROZEN_SEEDS]
    r_peak_mine = [refit_ep[config][s]["peak_e_rad"] for s in REFIT_SEEDS]
    f_peak_rep = comp[config]["frozen_peak_E_values"]
    r_peak_rep = comp[config]["refit_peak_E_values"]
    gap_check["peak_E_per_episode_exact"][config] = {
        "frozen_max_abs_diff": float(np.max(np.abs(np.array(f_peak_mine) - np.array(f_peak_rep)))),
        "refit_max_abs_diff": float(np.max(np.abs(np.array(r_peak_mine) - np.array(r_peak_rep))))}
    # per-episode 100-chunk mean E, recomputed from the raw body logs, must
    # match the refit report's values exactly (it used the 100-chunk definition)
    def mean100(root, cfg, seeds):
        vals = []
        for s in seeds:
            rows = [json.loads(ln) for ln in
                    (root / cfg / f"seed{s}" / "body_log.jsonl").read_text().splitlines() if ln.strip()]
            vals.append(float(np.mean([r["E_rad"] for r in rows])))
        return vals
    f_m100 = mean100(FROZEN_ROOT, config, FROZEN_SEEDS)
    r_m100 = mean100(REFIT_ROOT, config, REFIT_SEEDS)
    gap_check["mean_E_100chunk_per_episode_exact"][config] = {
        "frozen_max_abs_diff": float(np.max(np.abs(np.array(f_m100) - np.array(comp[config]["frozen_mean_E_values"])))),
        "refit_max_abs_diff": float(np.max(np.abs(np.array(r_m100) - np.array(comp[config]["refit_mean_E_values"])))),
        "section6_mean_E_frozen": float(np.mean([frozen_ep[config][s]["mean_e_rad"] for s in FROZEN_SEEDS])),
        "mean_E_100chunk_frozen": float(np.mean(f_m100))}
    for endpoint in ("peak_e_rad", "mean_e_rad"):
        f_vals = np.array([frozen_ep[config][s][endpoint] for s in FROZEN_SEEDS])
        r_vals = np.array([refit_ep[config][s][endpoint] for s in REFIT_SEEDS])
        m, lo, hi = bootstrap_ci_gap_independent(f_vals, r_vals, GAP_SEED)
        gaps[f"{config}_{endpoint}"] = {
            "frozen_mean": float(np.mean(f_vals)), "refit_mean": float(np.mean(r_vals)),
            "gap_refit_minus_frozen": float(m),
            "bootstrap_ci95": [float(m), float(lo), float(hi)]}
        print(f"  {config} {endpoint}: gap={m:.4f} CI95=[{lo:.4f},{hi:.4f}]")
    # peak E gap point estimate and CI against the refit report (same definition)
    rep_gap = comp[config]["paired_peak_E_gap_mean"]
    rep_ci = comp[config]["paired_peak_E_gap_ci"]
    mine = gaps[f"{config}_peak_e_rad"]
    gap_check["peak_E_gap_point_estimate"][config] = {
        "refit_report": float(rep_gap), "recomputed": float(mine["gap_refit_minus_frozen"]),
        "abs_diff": float(abs(mine["gap_refit_minus_frozen"] - rep_gap))}
    gap_check["peak_E_gap_ci"][config] = {
        "refit_report_ci": [float(rep_ci[0]), float(rep_ci[1])],
        "recomputed_ci": [float(mine["bootstrap_ci95"][1]), float(mine["bootstrap_ci95"][2])],
        "max_abs_diff": float(max(abs(mine["bootstrap_ci95"][1] - rep_ci[0]),
                                  abs(mine["bootstrap_ci95"][2] - rep_ci[1])))}
out["steps"]["frozen_vs_refit_gaps"] = gaps
out["steps"]["gap_check_vs_refit_report"] = gap_check
pk = gap_check["peak_E_per_episode_exact"]
m100 = gap_check["mean_E_100chunk_per_episode_exact"]
print(f"  peak E per-episode vs refit report: max abs diff "
      f"{max(max(v['frozen_max_abs_diff'], v['refit_max_abs_diff']) for v in pk.values()):.2e}")
print(f"  mean E (100-chunk) per-episode vs refit report: max abs diff "
      f"{max(max(v['frozen_max_abs_diff'], v['refit_max_abs_diff']) for v in m100.values()):.2e}")
print(f"  peak E gap point estimates vs refit report: max abs diff "
      f"{max(v['abs_diff'] for v in gap_check['peak_E_gap_point_estimate'].values()):.2e}")
print(f"  peak E gap CIs vs refit report: max abs diff "
      f"{max(v['max_abs_diff'] for v in gap_check['peak_E_gap_ci'].values()):.4f}")

# ---------------------------------------------------------------- step 9
print("step 9: materiality bands (INT frozen) and precision")
mat = {}
# M1: contact onset fraction over INT episodes with contact
int_onset = [frozen_ep["INT"][s]["contact_onset_fraction"] for s in FROZEN_SEEDS
             if frozen_ep["INT"][s]["contact_onset_fraction"] is not None]
mat["M1"] = {"quantity": "contact onset fraction, INT frozen, episodes with contact",
             "mean": float(np.mean(int_onset)), "n_contact": len(int_onset),
             "per_episode_min": float(np.min(int_onset)), "per_episode_max": float(np.max(int_onset)),
             "band": [0.787, 0.887],
             "inside": bool(0.787 <= float(np.mean(int_onset)) <= 0.887)}
# M3: peak E under sustained full drive is defined on arm (b) (preregistration
# section 10), so it is assessed on the characterisation arm (b) result, not
# on any Part 7 arm (a) configuration. Recomputed here from the raw logs.
b_peak_vals = np.array([char_ep["b"][s]["peak_e_rad"] for s in CHAR_SEEDS])
b_m, b_lo, b_hi = ci95_values(b_peak_vals)
mat["M3"] = {"quantity": "peak E under sustained full drive (arm (b), characterisation)",
             "mean": float(b_m),
             "ci": [float(b_lo), float(b_hi)],
             "prediction": E_MAX, "band": [E_MAX - 0.10, E_MAX + 0.10],
             "inside": bool(E_MAX - 0.10 <= b_m <= E_MAX + 0.10)}
# M4: INT MN9 rates against Part 3 values
m4 = {}
for side, ref in (("mn9_left_rate_hz", 92.57), ("mn9_right_rate_hz", 62.40)):
    mean = frozen_table["INT"][side]["mean"]
    lo_b, hi_b = ref * 0.75, ref * 1.25
    m4[side] = {"mean": float(mean), "reference": ref, "band": [lo_b, hi_b],
                "inside": bool(lo_b <= mean <= hi_b)}
mat["M4"] = m4
# M7: settle invalid rate
mat["M7"] = {"quantity": "settle-invalid episodes",
             "frozen_invalid": 0, "frozen_total": 260,
             "refit_invalid": 0, "refit_total": 220, "inside": True}
# M2 analogue: INT steady window (chunks 50-59), mean E vs E(r) table value
# at the window's mean pooled rate (r_window_hz), frozen r_hi
m2_diffs = []
for s in FROZEN_SEEDS:
    d = FROZEN_ROOT / "INT" / f"seed{s}"
    body = [json.loads(ln) for ln in (d / "body_log.jsonl").read_text().splitlines() if ln.strip()]
    win = [r for r in body if 50 <= r["chunk"] <= 59]
    e_mean = float(np.mean([r["E_rad"] for r in win]))
    r_mean = float(np.mean([r["r_window_hz"] for r in win]))
    e_table = float(np.clip((r_mean - R_LO) / (R_HI_FROZEN - R_LO), 0, 1) * E_MAX)
    m2_diffs.append(e_mean - e_table)
mat["M2_analogue_INT"] = {"quantity": "INT frozen steady window (chunks 50-59): mean E minus E(r) table value at the window mean pooled rate",
                          "mean_difference_rad": float(np.mean(m2_diffs)),
                          "per_episode_min": float(np.min(m2_diffs)),
                          "per_episode_max": float(np.max(m2_diffs)),
                          "band": [-0.10, 0.10],
                          "inside_mean": bool(-0.10 <= float(np.mean(m2_diffs)) <= 0.10),
                          "episodes_outside_band": int(np.sum((np.array(m2_diffs) < -0.10) | (np.array(m2_diffs) > 0.10)))}
out["steps"]["materiality_INT_frozen"] = mat
for k, v in mat.items():
    print(f"  {k}: {json.dumps(v)[:200]}")

# ---------------------------------------------------------------- step 10
print("step 10: write machine-readable record")
out["steps"]["family_part5"] = fam5
out["steps"]["family_part7_frozen"] = fam7
out["per_episode_endpoints"] = {
    "frozen": {cfg: {str(s): frozen_ep[cfg][s] for s in sorted(frozen_ep[cfg])}
               for cfg in sorted(frozen_ep)},
    "refit": {cfg: {str(s): refit_ep[cfg][s] for s in sorted(refit_ep[cfg])}
              for cfg in sorted(refit_ep)}}
out["bootstrap_settings"] = {
    "B_permutations": 10000, "B_bootstrap": 10000,
    "family_permutation_seeds": {"ac_peak": 6000, "ac_mean": 6001, "ab_peak": 6002,
                                 "ab_contact": 6003, "suppression": 6004,
                                 "lmn9_peak_e_rad": 6005, "lmn9_mean_e_rad": 6006,
                                 "lgrn_peak_e_rad": 6007, "lgrn_mean_e_rad": 6008},
    "endpoint_and_gap_bootstrap_seed": GAP_SEED,
    "bootstrap_stream": "spawned per comparison from its registered permutation seed "
                        "(SeedSequence(seed).spawn(1)); endpoint and gap CIs use seed 20261128",
    "paired_resampling_unit": "the seed (20 seeds per configuration); "
                             "lesion comparisons resample per-seed differences "
                             "d_j = lesion_j minus mean of the five matched controls at seed j"}
out["numpy_version"] = np.__version__
out["permutation_rng"] = "numpy default_rng (PCG64)"
json_path = WORK / "part7_analysis_values.json"
json_path.write_text(json.dumps(out, indent=2, default=str))
print("wrote", json_path, "SHA-256", sha256_file(json_path))
print("DONE")
