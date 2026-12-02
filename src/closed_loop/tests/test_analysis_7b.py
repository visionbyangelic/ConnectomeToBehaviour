"""Tests for the Part 7b analysis script.

Run with the brain env's pytest:
  envs/brain/bin/python -m pytest repo/src/closed_loop/tests/test_analysis_7b.py

I keep the checks here granular, one test per behaviour, so a failure
points at the exact endpoint, reading or inference rule that broke. The
synthetic episodes come from the script's own builder, so the expected
values are fixed by construction, not fitted to the output. The loader
tests read real records on disk when they exist and skip otherwise.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import analysis_7b as a7  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
CONTACT = set(range(25, 100))


def steady(seed=8000, **kw):
    kw.setdefault("contact_chunks", CONTACT)
    return a7._fake_episode(seed, **kw)


def test_endpoint_velocity_distance_rates():
    r = a7.endpoints(steady())
    assert abs(r["mean_forward_velocity_mm_s"] - 12.7) < 1e-9
    assert abs(r["distance_travelled_mm"] - 127.0) < 1e-9
    assert abs(r["adn_pooled_rate_mean_hz"] - 40.0) < 1e-9
    assert abs(r["adn1_rate_mean_hz"] - 20.0) < 1e-9
    assert abs(r["adn2_left_rate_mean_hz"] - 20.0) < 1e-9
    assert r["walking"] is True
    assert r["missing_fields"] == []


def test_endpoint_yaw_rate():
    r = a7.endpoints(steady(heading=[0.01 * k for k in range(100)]))
    assert abs(r["mean_abs_yaw_rate_rad_s"] - 0.1) < 1e-9
    assert a7.endpoints(steady())["mean_abs_yaw_rate_rad_s"] == 0.0


def test_endpoint_tripod():
    assert a7.endpoints(steady())["tripod_index"] == 1.0
    assert a7.endpoints(steady(leg_mode="all_on"))["tripod_index"] == 0.0


def test_endpoint_halt_latency():
    slow = [1.27] * 30 + [0.03] * 70
    r = a7.endpoints(steady(travel=slow))
    assert r["halt_chunk"] == 30
    assert r["halt_latency_chunks"] == 5
    assert abs(r["halt_latency_s"] - 0.5) < 1e-12


def test_endpoint_single_slow_chunk_is_not_a_halt():
    dip = [1.27] * 40 + [0.03] + [1.27] * 59
    assert a7.endpoints(steady(travel=dip))["halt_chunk"] is None


def test_halt_no_contact():
    assert a7.halt_reading(steady(contact_chunks=set()))["reading"] \
        == "No contact"


def test_halt_contact_before_chunk_14():
    ep = steady(contact_chunks=set(range(10, 100)))
    assert a7.halt_reading(ep)["reading"] == "Contact, no valid baseline"


def test_halt_baseline_below_20():
    ep = steady(adn1=[1] * 100, adn2=[0] * 100)
    assert a7.halt_reading(ep)["reading"] == "Contact, no valid baseline"


def test_halt_baseline_above_40():
    ep = steady(adn1=[3] * 100, adn2=[2] * 100)
    assert a7.halt_reading(ep)["reading"] == "Contact, no valid baseline"


def test_halt_valid_baseline_no_fall_no_halt():
    h = a7.halt_reading(steady())
    assert h["reading"] == "Valid baseline, no aDN fall, no body halt"
    assert abs(h["baseline_hz"] - 40.0) < 1e-9
    assert h["baseline_valid"] is True


def test_halt_fall_no_halt():
    fall = [2] * 27 + [0] * 73
    ep = steady(adn1=fall, adn2=fall)
    assert a7.halt_reading(ep)["reading"] \
        == "Valid baseline, aDN fall, no body halt"


def test_halt_halt_no_fall():
    slow = [1.27] * 30 + [0.03] * 70
    ep = steady(travel=slow)
    assert a7.halt_reading(ep)["reading"] \
        == "Valid baseline, body halt, no aDN fall"


def test_halt_fall_precedes_within_lag():
    fall = [2] * 27 + [0] * 73
    slow = [1.27] * 30 + [0.03] * 70
    h = a7.halt_reading(steady(travel=slow, adn1=fall, adn2=fall))
    assert h["reading"] == "aDN fall precedes body halt"
    assert h["fall_chunk"] == 27 and h["halt_chunk"] == 30
    assert h["lag_chunks"] == 3


def test_halt_fall_precedes_beyond_lag():
    fall = [2] * 27 + [0] * 73
    slow = [1.27] * 33 + [0.03] * 67
    h = a7.halt_reading(steady(travel=slow, adn1=fall, adn2=fall))
    assert h["reading"] == \
        "aDN fall precedes body halt by more than the lag bound"


def test_halt_body_first_and_coincident():
    fall30 = [2] * 30 + [0] * 70
    slow27 = [1.27] * 27 + [0.03] * 73
    assert a7.halt_reading(steady(travel=slow27, adn1=fall30,
                                  adn2=fall30))["reading"] == \
        "Body halt precedes or coincides with aDN fall"
    fall28 = [2] * 28 + [0] * 72
    slow28 = [1.27] * 28 + [0.03] * 72
    assert a7.halt_reading(steady(travel=slow28, adn1=fall28,
                                  adn2=fall28))["reading"] == \
        "Body halt precedes or coincides with aDN fall"


def test_halt_two_chunk_dip_is_not_a_fall():
    blip = [2] * 27 + [0, 0] + [2] * 71
    ep = steady(adn1=blip, adn2=blip)
    assert a7.halt_reading(ep)["fall_chunk"] is None


def test_halt_baseline_edges_valid():
    ep20 = steady(adn1=[1] * 100, adn2=[1] * 100)
    assert a7.halt_reading(ep20)["baseline_valid"] is True
    assert a7.halt_reading(steady())["baseline_valid"] is True


def test_anchor_pass_discrepancy_fail():
    five = [a7.endpoints(steady(8000 + i)) for i in range(5)]
    anch = a7.anchor_check(five)
    assert anch["passed"] is True and anch["discrepancy"] is False
    fast = [a7.endpoints(steady(8000 + i, travel=[1.50] * 100))
            for i in range(5)]
    anch_fast = a7.anchor_check(fast)
    assert anch_fast["passed"] is True and anch_fast["discrepancy"] is True
    slow = [a7.endpoints(steady(8000 + i, travel=[0.50] * 100))
            for i in range(5)]
    assert a7.anchor_check(slow)["passed"] is False


def test_sign_flip_holm_bootstrap_tost_wilson():
    assert a7.sign_flip_pvalue([0.0] * 20, 8801) == 1.0
    assert a7.sign_flip_pvalue([1.0] * 20, 8801) <= 0.001
    assert np.allclose(a7.holm_adjust([0.01, 0.04, 0.03]),
                       [0.03, 0.06, 0.06])
    m, lo, hi = a7.bootstrap_ci_paired([2.0] * 20, [1.0] * 20, 0)
    assert (m, lo, hi) == (1.0, 1.0, 1.0)
    assert a7.tost_equivalent((-1.0, 1.0), 3.175) is True
    assert a7.tost_equivalent((-4.0, 1.0), 3.175) is False
    lo, hi = a7.wilson_ci(0, 61)
    assert lo == 0.0 and abs(hi - 0.0592) < 0.001


def test_derangement_and_invalid_rule():
    assert a7.derangement(8000) == 8001
    assert a7.derangement(8019) == 8000
    assert all(a7.derangement(s) != s for s in range(8000, 8020))
    assert sorted(a7.derangement(s) for s in range(8000, 8020)) == \
        list(range(8000, 8020))
    inv = a7.apply_invalid_rule({8005})
    assert inv["drop_a"] == [8005] and inv["drop_c"] == [8005]
    assert inv["drop_b"] == [8004]
    assert a7.apply_invalid_rule({8000})["drop_b"] == [8019]


def _arms():
    seeds = list(range(8000, 8020))
    vel_a = [12.7 + 0.1 * ((i % 3) - 1) for i in range(20)]
    dist_a = [127.0 + 1.0 * ((i % 3) - 1) for i in range(20)]
    vel_b = [6.0 + 0.1 * ((i % 3) - 1) for i in range(20)]
    dist_b = [60.0 + 1.0 * ((i % 3) - 1) for i in range(20)]
    arm_a = {s: {"mean_forward_velocity_mm_s": vel_a[i],
                 "distance_travelled_mm": dist_a[i],
                 "walking": True, "contact": True}
             for i, s in enumerate(seeds)}
    arm_b = {s: {"mean_forward_velocity_mm_s": vel_b[i],
                 "distance_travelled_mm": dist_b[i],
                 "walking": True, "contact": True}
             for i, s in enumerate(seeds)}
    arm_c = {s: {"mean_forward_velocity_mm_s": 0.1,
                 "distance_travelled_mm": 1.0,
                 "walking": False, "contact": False} for s in seeds}
    return arm_a, arm_b, arm_c, vel_a, dist_a


def test_family_six_members_and_readings():
    arm_a, arm_b, arm_c, _, _ = _arms()
    lesion = {s: {"mean_forward_velocity_mm_s": 6.0,
                  "distance_travelled_mm": 60.0}
              for s in range(8100, 8120)}
    controls = {s: [{"mean_forward_velocity_mm_s": 12.0,
                     "distance_travelled_mm": 120.0} for _ in range(5)]
                for s in range(8100, 8120)}
    intact = {s: {"mean_forward_velocity_mm_s": 12.7,
                  "distance_travelled_mm": 127.0}
              for s in range(8100, 8120)}
    fam = a7.analyse_family(arm_a, arm_b, arm_c, lesion=lesion,
                            controls=controls, intact=intact)
    assert len(fam["family"]) == 6
    assert fam["members"]["ab_velocity"]["holm_p"] < 0.05
    assert fam["readings"]["ab"] == "Own-history advantage demonstrated"
    assert fam["readings"]["ac"] == \
        "Arm (a) differs from the no-drive control"
    assert fam["readings"]["lesion"].startswith("E-Pathway")
    assert fam["readings"]["sustained_walking"]["sustained"] is True


def test_family_four_members_without_lesion():
    arm_a, arm_b, arm_c, _, _ = _arms()
    fam = a7.analyse_family(arm_a, arm_b, arm_c, lesion_members=False)
    assert len(fam["family"]) == 4
    assert "lesion" not in fam["readings"]


def test_family_equivalence_reading():
    arm_a, arm_b, arm_c, vel_a, dist_a = _arms()
    seeds = list(range(8000, 8020))
    arm_b_eq = {s: {"mean_forward_velocity_mm_s":
                    vel_a[i] * 0.99 + (0.5 if i % 2 else -0.5),
                    "distance_travelled_mm":
                    dist_a[i] * 0.99 + (5.0 if i % 2 else -5.0),
                    "walking": True, "contact": True}
                for i, s in enumerate(seeds)}
    fam = a7.analyse_family(arm_a, arm_b_eq, arm_c, lesion_members=False)
    assert fam["readings"]["ab"] == "Own-history advantage not demonstrated"


def test_lesion_contrasts_set_dependent():
    lc = a7.lesion_contrasts({s: 10.0 for s in range(20)},
                             {s: [12.0, 12.0, 12.0, 12.0, 0.0]
                              for s in range(20)})
    assert lc["set_dependent"] is True
    lc2 = a7.lesion_contrasts({s: 6.0 for s in range(20)},
                              {s: [12.0] * 5 for s in range(20)})
    assert lc2["set_dependent"] is False
    assert abs(lc2["pooled_mean"] - (-6.0)) < 1e-9


def test_precision_projection():
    proj0 = a7.precision_projection(
        {"mean_forward_velocity_mm_s": [12.7] * 20,
         "distance_travelled_mm": [127.0] * 20})
    assert proj0["recommended_n"] == 20
    proj_wide = a7.precision_projection(
        {"mean_forward_velocity_mm_s": [5.0, 20.0] * 10,
         "distance_travelled_mm": [50.0, 200.0] * 10})
    assert proj_wide["recommended_n"] is None


def test_p7_check():
    assert a7.p7_check([0.95] * 5, [0.60] * 5)["passed"] is True
    assert a7.p7_check([0.95] * 5, [0.90] * 5)["passed"] is False


def test_loader_part2b_long_episode():
    path = REPO / "results" / "first_loop" / "ep_long_4203.json"
    if not path.exists():
        pytest.skip("no Part 2b records on disk")
    ep = a7.load_episode_json(path)
    r = a7.endpoints(ep)
    assert r["contact"] is False
    assert r["mean_abs_yaw_rate_rad_s"] is None
    assert r["tripod_index"] is None
    assert "food_contact_at_chunk_end" in r["missing_fields"]
    pooled = r["adn_pooled_rates_hz"]
    assert abs(float(np.mean(pooled[15:25])) - 30.0) < 1e-9
    assert a7._first_run_below(pooled, 15.0, 25, 3) is None


def test_loader_part5_record():
    d = REPO / "results" / "closed_loop" / "characterisation" / \
        "arm_a" / "seed5100"
    if not d.exists():
        pytest.skip("no Part 5 records on disk")
    r = a7.endpoints(a7.load_episode(d))
    assert r["food_event_field"] == "taste_event_at_chunk_end"
    assert abs(r["adn_pooled_rate_mean_hz"] - 0.0) < 1e-9


def test_self_test_passes(capsys):
    assert a7.self_test(repo_root=REPO) is True
    assert "PASS (61 checks)" in capsys.readouterr().out
