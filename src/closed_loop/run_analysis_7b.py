"""Run the frozen Part 7b analysis on the completed 200-episode run set.

I wrote this after the run set finished (4 Dec 2026, 200 of 200 VALID).
It loads every episode, computes the section 6 endpoints, the section 6.1
halt measurement on arm (a), the section 8.1 anchor check, sustained
walking, the section 7 six-member Holm family (lesion members included,
since the intervention runs exist), and the precision projection, using
only src/closed_loop/analysis_7b.py, which I verified with --self-test
(61 checks, PASS) before it touched these outputs. Nothing here re-fits
anything and nothing here changes the frozen preregistration.

Run from the repo root:
    envs/body/bin/python src/closed_loop/run_analysis_7b.py

Writes results/closed_loop/part7b/analysis_7b_report.json.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from closed_loop import analysis_7b as a7

REPO = Path(__file__).resolve().parents[2]
ROOT = REPO / "results" / "closed_loop" / "part7b"


def _dirs(sub, seeds):
    return {s: ROOT / sub / ("seed%d" % s) for s in seeds}


def main():
    char_seeds = list(range(8000, 8020))
    int_seeds = list(range(8100, 8120))

    arm_a = a7.load_episodes(_dirs("arm_a", char_seeds))
    arm_b = a7.load_episodes(_dirs("arm_b", char_seeds))
    arm_c = a7.load_episodes(_dirs("arm_c", char_seeds))
    intact = a7.load_episodes(_dirs("INT", int_seeds))
    lesion = a7.load_episodes(_dirs("L-aDN", int_seeds))
    controls = {
        i: a7.load_episodes(_dirs("C-aDN-%d" % i, int_seeds))
        for i in range(1, 6)
    }

    def eps(d):
        return {s: a7.endpoints(e) for s, e in d.items()}

    ep_a, ep_b, ep_c = eps(arm_a), eps(arm_b), eps(arm_c)
    ep_int = eps(intact)
    ep_les = eps(lesion)
    ep_ctl = {
        s: [eps(controls[i])[s] for i in range(1, 6)] for s in int_seeds
    }

    # Every episode must be VALID; the completion marker says 200/200.
    valid = {}
    for name, d in (("arm_a", ep_a), ("arm_b", ep_b), ("arm_c", ep_c),
                    ("INT", ep_int), ("L-aDN", ep_les)):
        valid[name] = sum(1 for e in d.values() if e is not None)
    for i in range(1, 6):
        valid["C-aDN-%d" % i] = sum(
            1 for e in eps(controls[i]).values() if e is not None)

    anchor = a7.anchor_check([ep_a[s] for s in range(8000, 8005)])
    sustained = a7.sustained_walking(ep_a)

    readings = [a7.halt_reading(arm_a[s], ep_a[s]) for s in char_seeds]
    halt = a7.halt_summary(readings)

    family = a7.analyse_family(ep_a, ep_b, ep_c, lesion=ep_les,
                               controls=ep_ctl, intact=ep_int)

    proj = a7.precision_projection({
        "mean_forward_velocity_mm_s": [
            ep_a[s]["mean_forward_velocity_mm_s"] for s in char_seeds],
        "distance_travelled_mm": [
            ep_a[s]["distance_travelled_mm"] for s in char_seeds],
    })

    # Control identity check: are the five matched-control spike tables
    # distinct from INT, or bit-identical to it? A control that changes
    # nothing is intact repeated, and the lesion comparison is then
    # effectively lesion vs intact. Read from the run-set progress file,
    # which records a spike-table hash per episode.
    progress = json.loads((ROOT / "run_set_progress.json").read_text())
    hashes = {e["unit"]: e["spike_table_sha256"]
              for e in progress["episodes"]}
    control_identity = {}
    for i in range(1, 6):
        same = sum(
            1 for s in int_seeds
            if hashes.get("C-aDN-%d_seed%d" % (i, s))
            == hashes.get("INT_seed%d" % s))
        control_identity["C-aDN-%d" % i] = {
            "seeds_identical_to_INT": same, "n_seeds": len(int_seeds)}
    control_identity["L-aDN_seeds_identical_to_INT"] = sum(
        1 for s in int_seeds
        if hashes.get("L-aDN_seed%d" % s)
        == hashes.get("INT_seed%d" % s))

    report = {
        "run_set": "part7b",
        "n_episodes": 200,
        "episodes_loaded": valid,
        "control_identity": control_identity,
        "anchor": anchor,
        "sustained_walking": sustained,
        "halt_summary": halt,
        "halt_readings": readings,
        "family": family,
        "precision_projection": proj,
        "arm_means": {
            name: {
                "mean_forward_velocity_mm_s": float(
                    sum(e["mean_forward_velocity_mm_s"]
                        for e in d.values()) / len(d)),
                "distance_travelled_mm": float(
                    sum(e["distance_travelled_mm"]
                        for e in d.values()) / len(d)),
                "contact_episodes": sum(
                    1 for e in d.values() if e["contact"]),
                "walking_episodes": sum(
                    1 for e in d.values() if e["walking"]),
            }
            for name, d in (("arm_a", ep_a), ("arm_b", ep_b),
                            ("arm_c", ep_c), ("INT", ep_int),
                            ("L-aDN", ep_les))
        },
    }
    out = ROOT / "analysis_7b_report.json"
    out.write_text(json.dumps(report, indent=2, default=str))
    print("wrote %s" % out)
    print("anchor passed: %s" % anchor["passed"])
    print("sustained walking: %s" % sustained["sustained"])
    print("halt summary: %s" % json.dumps(halt, default=str))
    for m, r in family["members"].items():
        print("%s: mean_diff=%.4g p=%.4g holm_p=%.4g ci95=%s equiv=%s" % (
            m, r["mean_diff"], r["p"], r["holm_p"], r["ci95"],
            r.get("tost_equivalent")))
    print("readings: %s" % json.dumps(family["readings"], default=str))


if __name__ == "__main__":
    main()
