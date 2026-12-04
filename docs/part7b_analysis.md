# Part 7b walk/halt: analysis

Status: analysis complete, 4 Dec 2026. This report states the results of the Part 7b walk/halt experiment, run under the frozen preregistration docs/walk_halt_preregistration.md (tag part7b-prereg-v1).

What I analysed: 200 episodes, all VALID, 0 invalid, invalid rate 0.0. Characterisation arms (a), (b) and (c), seeds 8000 to 8019, 20 episodes each. Intervention configurations INT, L-aDN and C-aDN-1 to C-aDN-5, seeds 8100 to 8119 shared, 20 episodes each. The run set finished 4 Dec 2026 at about 04:21 WAT after thirteen VM restarts, each resumed from the checkpoint with nothing lost. No new episodes were run for this analysis and no results files were modified.

## 1. How I ran the analysis

I used src/closed_loop/analysis_7b.py, the script built and verified against the frozen text before any episode ran. Its self-test passes (61 checks), re-run on 4 Dec 2026 before it touched these outputs. I ran it through src/closed_loop/run_analysis_7b.py, which loads all 200 episodes, computes the section 6 endpoints, the section 6.1 halt measurement on arm (a), the section 8.1 anchor check, sustained walking, the section 7 six-member Holm family with the lesion members, and the precision projection. The machine-readable record is results/closed_loop/part7b/analysis_7b_report.json.

Statistics follow preregistration section 7. Percentile bootstrap, 10,000 resamples, 95% intervals, alpha 0.05. Permutation p-values with B = 10,000 and the sign-flip construction per family member; the smallest p this construction can report is 1/10,001, about 0.0001. Holm across the six-member family. TOST uses the 90% CI within plus or minus 25% of the intact-condition mean. A difference is claimed only where the Holm-adjusted p is below 0.05. The halt readings are not members of the Holm family: they carry counts with Wilson 95% CIs, decided by the pre-written ordering rules.

## 2. Anchor and walking

The anchor passed. Arm (a) seeds 8000 to 8004: mean forward velocity over chunks 10 to 19 is 13.50 mm/s, inside the 9.5 to 15.9 mm/s band, 5 of 5 episodes walking, no discrepancy from 12.7 mm/s.

Sustained walking holds for arm (a): walking in 20 of 20 episodes, contact in 20 of 20.

Arm means (20 seeds each):

| Arm | Mean forward velocity (mm/s) | Distance (mm) | Contact | Walking |
|---|---|---|---|---|
| (a) closed loop | 13.41 | 129.5 | 20/20 | 20/20 |
| (b) open-loop replay | 13.48 | 130.1 | 20/20 | 20/20 |
| (c) no drive | 0.004 | 0.04 | 0/20 | 0/20 |
| INT | 13.39 | 129.3 | 20/20 | 20/20 |
| L-aDN | 11.65 | 112.4 | 20/20 | 20/20 |

## 3. The halt measurement

All 20 arm (a) episodes made food contact, at chunks 22 to 25. The halt measurement could be read on 6 of them. The other 14 fall under "Contact, no valid baseline": their pre-contact pooled aDN rate ran at 41 to 51 Hz, above the frozen 20 to 40 Hz baseline window, so the frozen rule cannot read a fall on them. No episode failed on the low side and none contacted before chunk 14.

In the 6 episodes with a valid baseline (34, 36, 38, 40, 40 and 40 Hz), the reading is the same in every one: "Valid baseline, no aDN fall, no body halt". The descending signal did not fall by half after contact, and the body did not stop. The precedes count is 0 of 6, consistent with chance falls.

So the fly does not stop at food in any episode the frozen rule can read, and the rule cannot read most episodes because the pre-contact aDN rate runs above its ceiling. The halt question is not answered by a halt; it is limited by the baseline window. This is the Reading 2 gap, now measured: the baseline window excludes the rate the brain actually runs at before contact.

## 4. The six-member Holm family

| Member | Mean difference | 95% CI | p | Holm p | TOST equivalent |
|---|---|---|---|---|---|
| (a) vs (c) velocity | +13.41 mm/s | [13.30, 13.50] | 0.0001 | 0.0006 | No |
| (a) vs (c) distance | +129.4 mm | [128.4, 130.4] | 0.0001 | 0.0006 | No |
| (a) vs (b) velocity | -0.069 mm/s | [-0.20, 0.07] | 0.32 | 0.64 | Yes |
| (a) vs (b) distance | -0.66 mm | [-1.89, 0.61] | 0.34 | 0.64 | Yes |
| L-aDN vs pooled C-aDN velocity | -1.74 mm/s | [-1.90, -1.57] | 0.0001 | 0.0006 | Yes |
| L-aDN vs pooled C-aDN distance | -16.91 mm | [-18.52, -15.26] | 0.0001 | 0.0006 | Yes |

Readings. Closed vs open loop: "Own-history advantage not demonstrated". The fly walks the same whether it steers itself or replays a recording; its own sensory history adds nothing to speed or distance here. Closed vs no drive: "Arm (a) differs from the no-drive control", as expected. Lesion: "E-Pathway (walking, selected aDN1 + aDN2-left output set)", not set-dependent.

The lesion members are claimed AND equivalent, the same pattern as Part 7 member 6. The lesion slows the fly by 1.74 mm/s on an intact 13.39 mm/s, a 13.0% slowing (distance 13.1%), with the 95% CI entirely below zero and entirely inside the plus or minus 25% equivalence bound. It is a real change, below the materiality band. This matches the measured premise response of section 3, a 16.4% fall in decoded command, also below the 25% band. The lesion result is a perturbation result, not a test of the selected set at that band.

## 5. The matched controls are intact

I checked the spike-table hashes in the run-set progress file. All five matched-control configurations are bit-identical to INT at all 20 seeds: the same SHA-256 at every seed, for C-aDN-1 through C-aDN-5. L-aDN differs from INT at all 20 seeds. The control sets were selected on a baseline rate of 0.0 Hz (src/closed_loop/matched_controls_7b.json): silent neurons. Blocking their output weights changes nothing in these episodes, so each control episode is the intact episode repeated.

The lesion comparison is therefore effectively lesion versus intact, not lesion versus five distinct active control lesions. The numbers above are unchanged, they follow the frozen script exactly, but the "matched control" design did not produce five independent controls. The per-set mean differences are identical across all five sets (-1.74 mm/s, -16.91 mm), because the sets are identical. This limitation travels with the lesion reading, alongside the frozen ones: neuropil matching was not feasible, and the right aDN2 identification is unresolved.

## 6. Precision

The precision projection recommends N = 20 and meets the target at 20 on both primary endpoints. The projected 95% CI half-width at N = 20 is 0.11 mm/s on velocity (target 2.01) and 1.12 mm on distance (target 19.42). No extension is needed.

## 7. What this leaves

The walk/halt experiment ran clean: 200 of 200 valid, anchor passed, sustained walking demonstrated, precision met. Three findings stand. First, the fly walks to food and does not stop there, in the episodes the frozen rule can read. Second, the closed loop adds nothing over open-loop replay for walking speed and distance. Third, blocking the selected aDN1 + aDN2-left output set slows walking by about 13%, a real but sub-material perturbation.

Two limitations travel with those findings. The halt measurement could be read on only 6 of 20 episodes because the pre-contact aDN rate runs at 41 to 51 Hz, above the frozen 20 to 40 Hz window. And the five matched controls are bit-identical to intact, so the lesion comparison has no active control arm behind it. Both are properties of the frozen design as executed, recorded here rather than re-run or reworded.
