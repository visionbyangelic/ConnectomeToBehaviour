# Part 7 feeding intervention: analysis

Status: analysis complete, amended (Amendment Pass 5, 29 Nov 2026). Conclusions added 29 Nov 2026, awaiting check. This report states the results and the conclusions of the Part 7 feeding intervention experiment.

What I analysed: 13 configurations (INT intact; L-MN9; L-GRN; C-MN9-1 to C-MN9-5; C-GRN-1 to C-GRN-5 matched controls), all in the arm (a) closed loop configuration. Frozen evaluation: 260 episodes, seeds 5200 to 5219 shared, under the frozen decoder (r_hi 172.64875034982174 Hz). Refit evaluation: 220 episodes, seeds 5300 to 5319 shared, each non-degenerate configuration under its own r_hi^X. L-GRN is degenerate (r_hi 0.0 Hz) and ran no refit evaluation episodes. INT has no refit evaluation episodes either, since its refit is the section 4 calibration itself. Calibration: 120 episodes, seeds 5400 to 5519.

The frozen evaluation is the primary analysis. The refit evaluation is the registered sensitivity check (preregistration section 8.2). No new episodes were run for this analysis and no results files were modified.

## 1. How I ran the analysis

I used the corrected analysis code in src/closed_loop/analysis.py, post-amendment version, SHA-256 0e2c1c7e29febe06ef2ee0e43d6727d4770f201a68c9e72b02ecda052cac97f1. Its self-test passes. I passed arm="a" explicitly for every Part 7 episode, since the default gives the wrong duty cycle for arm (a).

Before touching the Part 7 data, I re-ran the check from the analysis-code amendment: the corrected code reproduces the section 6 values in results/closed_loop/characterisation_analysis_audit.json exactly on all 100 characterisation episodes, 0 mismatches. I then recomputed the five Part 5 family members from the raw logs with the corrected code. All five match the audit and the reconciliation exactly: member 1 (a) vs (c) peak E, difference plus 2.0426, p 1/10001; member 2 (a) vs (c) mean E, difference plus 1.7925, p 1/10001; member 3 (a) vs (b) peak E, difference plus 0.0126, 95% CI minus 0.0034 to plus 0.0275, p 0.145385; member 4 (a) vs (b) contact duration on the registered whole-episode definition, difference plus 3.4900 s, 95% CI 2.7500 to 3.9100, p 1/10001 (the reconciled member, not the audit diagnostic); member 5 suppression, mean s_i minus 0.7840, ratio 0.121, 95% CI 0.116 to 0.127, per-side L 0.097, R 0.158, p 1/10001.

I checked every Part 7 episode structurally before computing anything: manifest seed, r_hi_hz against the frozen value or the configuration's r_hi^X record, block_output IDs against the frozen matched-controls artefact (L-GRN target identical to data/neuron_sets/sugar_grn_right.csv), INT carrying no block_output key, both logs exactly 100 lines, 100 chunks completed, validity VALID. Frozen: 260 checked, 0 problems. Refit: 220 checked, 0 problems.

Statistics follow preregistration section 7, with one disclosed exception: the endpoint and gap bootstrap seed 20261128 is the rung ratio bootstrap seed, reused here as an analysis seed only (Disclosure 10). Percentile bootstrap, 10,000 resamples, 95% intervals, alpha 0.05. Each comparison's bootstrap stream is spawned from its registered permutation seed (SeedSequence(seed).spawn(1)). Paired-comparison bootstraps resample seed pairs. Endpoint and gap CIs use seed 20261128. Permutations: B equals 10,000, p equals (1 plus the count of |T*| at least |Tobs|) divided by (B plus 1), so the smallest unadjusted p is 1/10001, about 0.0001. Members 1 to 4 are sign-flip tests of the 20 per-seed paired differences, and member 5 sign-flips the per-seed s_i values. Lesion members use seed-stratified label permutation (within each seed stratum of 6 episodes, one drawn as pseudo-lesion; group sizes preserved 20/100). TOST uses the 90% CI within bounds rule. A difference is claimed only where the Holm-adjusted p is below 0.05.

TOST bounds: the preregistration registers the rule (rates plus or minus 25% of the intact-arm mean or plus or minus 5 Hz, whichever is wider; suppression ratio plus or minus 0.15; E endpoints plus or minus 25% of the intact arm's mean). I used rule-based bounds throughout: peak E plus or minus 0.5110750 rad and mean E plus or minus 0.4387425 rad (25% of the INT frozen means, 2.0443001 and 1.7549701 rad, stated unrounded; the script computed the bounds from the unrounded means). The code's hardcoded TOST_BOUNDS (peak E 0.44, mean E 0.22, contact duration 1.2 s) were not used. See section 7 for the contact-duration bound note.

The machine-readable record of every computed number (per-episode endpoints for all 480 episodes, comparison statistics, Holm values, gap values, bootstrap settings and seeds) is work/part7_analysis_values.json, SHA-256 170b571e8be136233a9b1d95b7f16f29832c7a783a6a476b64393484c7c47a87. The script that produced it is work/part7_analysis.py, SHA-256 7bde96fda34fe1b4fa431aded3cfc9e9a59995fb1d22e1aec15ba3382bc9c9da. Re-running it reproduces the file byte-identically (same SHA-256 on repeat runs). For every family member the JSON records the permutation seed, the number of permutations drawn as executed, the count of permuted statistics at least as extreme as the observed statistic, the unrounded p-value and the Holm-adjusted value (steps family_part5 and family_part7_frozen), and the top level records the NumPy version (1.26.4) and the RNG (numpy default_rng, PCG64).

Definitions used below: peak E is the maximum E over the episode; mean E is the mean E over stimulus chunks 0 to 59 (section 6 endpoint 2); MN9 rates are means over chunks 0 to 59, left and right separately; contact duration is taste-event ON time within the whole episode, chunks 0 to 99 (section 6 endpoint 7, corrected definition); duty cycle is ON chunks divided by the gate-armed period (arm (a): chunks 20 to 99); extension onset latency is the number of chunks from t = 0 to onset, where onset is the first chunk of the first two-chunk run of E at or above 0.10 rad (section 6 endpoint 5), and episodes with no onset are recorded as no-onset, not censored; contact onset fraction is achieved E divided by E_max (2.1746 rad, 0.7695 of the raw published extremes, 2.8258 rad) at the first chunk whose end-state has the taste event ON, and is undefined when there is no contact; ignition (arm (a) only) is contact at all AND any gate-ON chunk in 20 to 59. E_max is 2.1746 rad at every citation in this report, 0.7695 of the raw published extremes (2.8258 rad). All CIs below are 95% bootstrap CIs unless labelled 90% for TOST.

## 2. Endpoint tables

Means with 95% bootstrap CIs over the 20 seeds. Contact and ignition are counts out of 20. Contact onset fraction is the mean over episodes with contact only, with its 95% CI bootstrapped over those episodes; the Contact column gives the denominator n for each row, and the n is repeated in the Onset frac cell. Where a configuration has no contact episode the fraction is undefined and no CI is given.

### 2.1 Frozen evaluation (seeds 5200 to 5219, frozen decoder)

| Config | Peak E (rad) | Mean E (rad) | MN9 L (Hz) | MN9 R (Hz) | Contact dur (s) | Duty cycle | Onset frac | Longest stretch (s) | Contact | Ignition |
|---|---|---|---|---|---|---|---|---|---|---|
| INT | 2.0443 [2.0266, 2.0555] | 1.7550 [1.6272, 1.8441] | 89.23 [81.82, 94.48] | 60.92 [56.14, 64.37] | 8.715 [7.665, 9.465] | 0.912 [0.778, 1.000] | 0.8492 [0.8468, 0.8515] (n=20) | 8.715 | 20/20 | 20/20 |
| L-MN9 | 2.0209 [1.9932, 2.0455] | 1.6552 [1.4672, 1.8133] | 84.19 [73.73, 93.01] | 56.16 [48.97, 62.25] | 7.835 [6.355, 9.045] | 0.814 [0.634, 0.959] | 0.8478 [0.8447, 0.8511] (n=20) | 7.805 | 20/20 | 18/20 |
| L-GRN | 0.0000 [0.0000, 0.0000] | 0.0000 [0.0000, 0.0000] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | none | 0.000 | 0/20 | 0/20 |
| C-MN9-1 | 2.0239 [1.9988, 2.0447] | 1.6284 [1.4403, 1.7870] | 82.99 [72.60, 91.58] | 54.43 [47.46, 60.17] | 7.620 [6.170, 8.830] | 0.805 [0.631, 0.952] | 0.8488 [0.8461, 0.8514] (n=20) | 7.550 | 20/20 | 19/20 |
| C-MN9-2 | 1.7069 [1.6755, 1.7363] | 0.5839 [0.5739, 0.5938] | 25.65 [25.14, 26.14] | 17.93 [17.52, 18.35] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | none | 0.000 | 0/20 | 0/20 |
| C-MN9-3 | 1.8471 [1.8258, 1.8661] | 0.6991 [0.6621, 0.7372] | 33.24 [31.24, 35.31] | 19.21 [18.14, 20.32] | 0.475 [0.290, 0.665] | 0.024 [0.012, 0.038] | 0.8516 [0.8488, 0.8544] (n=13) | 0.455 | 13/20 | 9/20 |
| C-MN9-4 | 1.8876 [1.8559, 1.9210] | 0.9447 [0.7845, 1.1228] | 42.26 [34.15, 51.38] | 31.23 [25.27, 37.90] | 1.820 [0.955, 2.830] | 0.152 [0.059, 0.264] | 0.8460 [0.8440, 0.8479] (n=15) | 1.755 | 15/20 | 11/20 |
| C-MN9-5 | 2.0416 [2.0178, 2.0566] | 1.7351 [1.5639, 1.8559] | 88.15 [78.74, 94.83] | 60.01 [53.58, 64.60] | 8.605 [7.355, 9.465] | 0.901 [0.753, 1.000] | 0.8511 [0.8482, 0.8541] (n=20) | 8.550 | 20/20 | 19/20 |
| C-GRN-1 | 1.9641 [1.9340, 1.9926] | 1.4704 [1.2519, 1.6772] | 61.59 [51.47, 71.24] | 61.26 [51.28, 70.88] | 6.445 [4.745, 8.075] | 0.669 [0.471, 0.857] | 0.8473 [0.8450, 0.8500] (n=20) | 6.385 | 20/20 | 16/20 |
| C-GRN-2 | 0.9880 [0.9562, 1.0208] | 0.3167 [0.3088, 0.3242] | 20.10 [19.69, 20.50] | 4.77 [4.48, 5.08] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | none | 0.000 | 0/20 | 0/20 |
| C-GRN-3 | 1.3009 [1.2703, 1.3308] | 0.4248 [0.4123, 0.4376] | 23.03 [22.52, 23.50] | 9.34 [8.93, 9.78] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | none | 0.000 | 0/20 | 0/20 |
| C-GRN-4 | 2.0587 [2.0585, 2.0589] | 1.9832 [1.9768, 1.9893] | 97.63 [96.92, 98.29] | 79.41 [78.83, 80.03] | 9.605 [9.575, 9.640] | 1.000 [1.000, 1.000] | 0.8558 [0.8521, 0.8596] (n=20) | 9.605 | 20/20 | 20/20 |
| C-GRN-5 | 1.7548 [1.7103, 1.7913] | 0.5939 [0.5718, 0.6207] | 27.76 [26.69, 29.09] | 16.81 [16.17, 17.61] | 0.075 [0.000, 0.165] | 0.004 [0.000, 0.011] | 0.8537 [0.8439, 0.8600] (n=3) | 0.075 | 3/20 | 2/20 |

Two facts in this table I want the panel to see plainly. First, the matched controls span almost the whole range: C-GRN-4 peaks at 2.0587 rad with mean E 1.9832, above INT on both, while C-GRN-2 peaks at 0.9880 rad with mean E 0.3167 and no contact at all. The pooled control mean averages over very different sets, so the per-set means in section 3 matter as much as the pooled comparison. Second, L-MN9 frozen sits close to INT on peak E (2.0209 vs 2.0443) and on MN9 rates (L 84.19 vs 89.23, R 56.16 vs 60.92), with contact in 20/20 episodes and ignition in 18/20, while L-GRN is exactly zero on every endpoint in all 20 episodes.

INT frozen persistence to the end of the episode: the taste event is ON at chunk 99 in 18 of 20 episodes. The two exceptions are seed 5216 (last ON chunk 25) and seed 5217 (last ON chunk 32). That is the same 2/20 dropout as the characterisation baseline.

### 2.2 Refit evaluation (seeds 5300 to 5319, each configuration under its own r_hi^X)

INT has no refit evaluation episodes (its refit is the section 4 calibration itself) and L-GRN ran none (degenerate, r_hi 0.0 Hz). The r_hi^X values used: L-MN9 168.2958659350477 Hz; C-MN9-1 171.40738725463828; C-MN9-2 143.532806292193; C-MN9-3 152.26550023501633; C-MN9-4 157.70651756334206; C-MN9-5 172.86823731841815; C-GRN-1 165.55356090776894; C-GRN-2 86.07268488014275; C-GRN-3 114.4746763414514; C-GRN-4 191.82395220732104; C-GRN-5 149.45339708509593.

| Config | Peak E (rad) | Mean E (rad) | MN9 L (Hz) | MN9 R (Hz) | Contact dur (s) | Duty cycle | Onset frac | Longest stretch (s) | Contact | Ignition |
|---|---|---|---|---|---|---|---|---|---|---|
| L-MN9 | 2.0468 [2.0354, 2.0569] | 1.7934 [1.6715, 1.8791] | 89.57 [82.98, 94.13] | 60.23 [55.38, 63.82] | 8.630 [7.585, 9.470] | 0.891 [0.760, 1.000] | 0.8487 [0.8455, 0.8524] (n=20) | 8.610 | 20/20 | 20/20 |
| C-MN9-1 | 2.0427 [2.0298, 2.0524] | 1.7870 [1.7206, 1.8315] | 90.87 [87.11, 93.50] | 60.29 [57.17, 62.53] | 8.455 [7.565, 9.160] | 0.889 [0.776, 0.978] | 0.8494 [0.8468, 0.8523] (n=20) | 8.435 | 20/20 | 20/20 |
| C-MN9-2 | 2.0511 [2.0438, 2.0566] | 1.8096 [1.7671, 1.8383] | 76.14 [73.92, 77.58] | 52.80 [51.04, 54.14] | 8.715 [8.075, 9.165] | 0.950 [0.866, 1.000] | 0.8465 [0.8440, 0.8491] (n=20) | 8.595 | 20/20 | 20/20 |
| C-MN9-3 | 2.0194 [1.9943, 2.0408] | 1.5909 [1.3822, 1.7698] | 75.78 [64.85, 85.00] | 42.99 [36.79, 48.34] | 7.230 [5.730, 8.520] | 0.747 [0.558, 0.908] | 0.8512 [0.8471, 0.8556] (n=20) | 7.200 | 20/20 | 19/20 |
| C-MN9-4 | 2.0392 [2.0196, 2.0536] | 1.6933 [1.5252, 1.8274] | 75.51 [67.31, 82.09] | 56.01 [49.83, 60.98] | 7.620 [6.310, 8.760] | 0.784 [0.627, 0.923] | 0.8517 [0.8484, 0.8550] (n=20) | 7.620 | 20/20 | 19/20 |
| C-MN9-5 | 2.0526 [2.0482, 2.0562] | 1.8458 [1.8320, 1.8600] | 94.35 [93.47, 95.33] | 64.75 [63.88, 65.57] | 9.410 [9.340, 9.480] | 1.000 [1.000, 1.000] | 0.8505 [0.8477, 0.8535] (n=20) | 9.410 | 20/20 | 20/20 |
| C-GRN-1 | 2.0418 [2.0305, 2.0511] | 1.7876 [1.6619, 1.8584] | 73.99 [68.25, 77.27] | 72.91 [67.36, 76.14] | 8.825 [7.860, 9.440] | 0.918 [0.799, 0.995] | 0.8511 [0.8475, 0.8549] (n=20) | 8.775 | 20/20 | 19/20 |
| C-GRN-2 | 1.9186 [1.8642, 1.9669] | 0.9137 [0.7270, 1.1180] | 29.65 [23.16, 36.76] | 6.92 [5.25, 8.73] | 1.690 [0.940, 2.500] | 0.124 [0.046, 0.210] | 0.8507 [0.8478, 0.8541] (n=18) | 1.570 | 18/20 | 9/20 |
| C-GRN-3 | 1.9804 [1.9420, 2.0153] | 0.9338 [0.8048, 1.0748] | 34.97 [29.77, 40.77] | 13.88 [11.61, 16.45] | 1.835 [1.260, 2.475] | 0.125 [0.063, 0.204] | 0.8511 [0.8486, 0.8536] (n=18) | 1.775 | 18/20 | 14/20 |
| C-GRN-4 | 2.0471 [2.0372, 2.0549] | 1.8494 [1.8332, 1.8659] | 97.06 [96.20, 97.95] | 79.61 [78.59, 80.58] | 9.380 [9.265, 9.480] | 0.995 [0.985, 1.000] | 0.8478 [0.8450, 0.8507] (n=20) | 9.350 | 20/20 | 20/20 |
| C-GRN-5 | 1.9808 [1.9475, 2.0133] | 1.1169 [0.9316, 1.3134] | 48.19 [39.32, 57.72] | 29.93 [24.30, 35.97] | 3.420 [2.230, 4.750] | 0.281 [0.139, 0.443] | 0.8484 [0.8457, 0.8511] (n=20) | 3.395 | 20/20 | 15/20 |

## 3. The registered comparisons

The Holm family has nine members in fixed order, permutation seeds 6000 to 6008. Members 1 to 5 come from the Part 5 characterisation, recomputed here from the raw logs with the corrected code (section 1). Members 6 to 9 come from this Part 7 analysis, frozen variant only. A difference is claimed only where the Holm-adjusted p is below 0.05. Precision target for each lesion member: the 95% CI half-width at most 15% of the INT frozen mean for that endpoint (peak E 0.3066 rad, mean E 0.2632 rad). All four lesion members meet it.

| Member | Comparison | Endpoint | Difference [95% CI] | p (unadjusted) | Holm-adjusted p | Claimed |
|---|---|---|---|---|---|---|
| 1 (seed 6000) | (a) vs (c) | Peak E (rad) | plus 2.0426 [2.0322, 2.0513] | 0.0001 (1/10001) | 0.0009 | Yes |
| 2 (seed 6001) | (a) vs (c) | Mean E (rad) | plus 1.7925 [1.7057, 1.8443] | 0.0001 (1/10001) | 0.0009 | Yes |
| 3 (seed 6002) | (a) vs (b) | Peak E (rad) | plus 0.0126 [minus 0.0034, 0.0275] | 0.1454 | 0.1454 | No |
| 4 (seed 6003) | (a) vs (b) | Contact duration (s), whole-episode definition, reconciled | plus 3.4900 [2.7500, 3.9100] | 0.0001 (1/10001) | 0.0009 | Yes |
| 5 (seed 6004) | (d) vs (b) | Suppression, mean s_i | minus 0.7840; ratio 0.121 [0.116, 0.127] | 0.0001 (1/10001) | 0.0009 | Yes |
| 6 (seed 6005) | L-MN9 vs pooled C-MN9 | Peak E (rad) | plus 0.1195 [0.0850, 0.1500] | 0.0008 | 0.0016 | Yes |
| 7 (seed 6006) | L-MN9 vs pooled C-MN9 | Mean E (rad) | plus 0.5370 [0.3395, 0.7088] | 0.0001 (1/10001) | 0.0009 | Yes |
| 8 (seed 6007) | L-GRN vs pooled C-GRN | Peak E (rad) | minus 1.6133 [minus 1.6287, minus 1.5982] | 0.0001 (1/10001) | 0.0009 | Yes |
| 9 (seed 6008) | L-GRN vs pooled C-GRN | Mean E (rad) | minus 0.9578 [minus 0.9992, minus 0.9135] | 0.0001 (1/10001) | 0.0009 | Yes |

How the Holm adjustment runs, so the arithmetic is checkable: sorted ascending, the seven members at 1/10001 (members 1, 2, 4, 5, 7, 8 and 9) occupy ranks 1 to 7, member 6 (p 0.00079992) is rank 8 with multiplier 2, giving 2 times 0.00079992 = 0.00159984, reported as 0.0016, and member 3 (p 0.14538546) is rank 9 with multiplier 1. The running maximum is enforced, so the seven 1/10001 members adjust to 9 times 1/10001 = 0.00089991, reported as 0.0009, and member 6 adjusts to max(0.00089991, 0.00159984) = 0.00159984, reported as 0.0016. The tie order among the seven members at 1/10001 does not change any adjusted value, since they share the same unadjusted p. The script's Holm implementation produces the adjusted values in the JSON's holm_family_of_nine step, which records the fixed member order and each member's unrounded p and adjusted p; those adjusted values are exactly the ones this sorted ordering gives.

For members 6 to 9 the lesion mean and pooled control mean are: member 6, L-MN9 2.0209 vs pooled C-MN9 1.9014; member 7, L-MN9 1.6552 vs pooled C-MN9 1.1182; member 8, L-GRN 0.0000 vs pooled C-GRN 1.6133; member 9, L-GRN 0.0000 vs pooled C-GRN 0.9578.

### 3.1 Per-set means (section 8 rule)

Per-set means are reported alongside the pooled comparison. A targeted-vs-pooled difference that reverses against a majority of individual sets (3 or more of 5) would be reported as set-dependent, not pooled away. Neither family meets that threshold, but the L-MN9 peak E comparison comes closest, with 2 of 5 sets reversing.

L-MN9 minus each C-MN9 set, peak E: C-MN9-1 minus 0.0030 (set mean 2.0239); C-MN9-2 plus 0.3140 (1.7069); C-MN9-3 plus 0.1738 (1.8471); C-MN9-4 plus 0.1332 (1.8876); C-MN9-5 minus 0.0208 (2.0416). The pooled peak E difference of plus 0.1195 is carried mainly by C-MN9-2 and C-MN9-3; against C-MN9-1 and C-MN9-5 the lesion is slightly below the set.

L-MN9 minus each C-MN9 set, mean E: C-MN9-1 plus 0.0268 (set mean 1.6284); C-MN9-2 plus 1.0713 (0.5839); C-MN9-3 plus 0.9561 (0.6991); C-MN9-4 plus 0.7105 (0.9447); C-MN9-5 minus 0.0799 (1.7351). One reversal (C-MN9-5).

L-GRN minus each C-GRN set, peak E: C-GRN-1 minus 1.9641 (set mean 1.9641); C-GRN-2 minus 0.9880 (0.9880); C-GRN-3 minus 1.3009 (1.3009); C-GRN-4 minus 2.0587 (2.0587); C-GRN-5 minus 1.7548 (1.7548). No reversals.

L-GRN minus each C-GRN set, mean E: C-GRN-1 minus 1.4704 (set mean 1.4704); C-GRN-2 minus 0.3167 (0.3167); C-GRN-3 minus 0.4248 (0.4248); C-GRN-4 minus 1.9832 (1.9832); C-GRN-5 minus 0.5939 (0.5939). No reversals.

### 3.2 TOST equivalence (rule-based bounds)

Peak E bound plus or minus 0.5110750 rad; mean E bound plus or minus 0.4387425 rad (25% of the INT frozen means, stated unrounded). Suppression ratio bound plus or minus 0.15.

- Member 6 (L-MN9 peak E): 90% CI [0.0908, 0.1454] lies inside plus or minus 0.5110750. Equivalence demonstrated under the registered bound, and the difference is also claimed under Holm (p adjusted 0.0016). Both hold at once: the sharp null is rejected at Holm-adjusted p = 0.0016, and the difference is small relative to the registered plus or minus 25% band. I flag this plainly because the two statements read as opposites and they are not.
- Member 7 (L-MN9 mean E): 90% CI [0.3749, 0.6856] is not inside plus or minus 0.4387425 (upper end outside). Equivalence not demonstrated. The difference is claimed under Holm.
- Member 8 (L-GRN peak E): 90% CI [minus 1.6263, minus 1.6004], far outside plus or minus 0.5110750. Equivalence not demonstrated. The difference is claimed under Holm.
- Member 9 (L-GRN mean E): 90% CI [minus 0.9930, minus 0.9205], far outside plus or minus 0.4387425. Equivalence not demonstrated. The difference is claimed under Holm.
- Member 5 (suppression): the 90% CI of the ratio, [0.117, 0.126], is far below the equivalence band [0.85, 1.15]. Equivalence not demonstrated (as in the characterisation report).
- Member 3 ((a) vs (b) peak E): equivalent under the registered rule (90% CI [minus 0.001, 0.025] inside plus or minus 0.5110750 rad), as in the characterisation report; not claimed under Holm.
- Member 4 (contact duration): 90% CI [2.840, 3.900] s against the rule-based bound plus or minus 2.24875 s (25% of the characterisation arm (a) mean 8.995 s, the bound for this Part 5 member recomputed here; distinct from 25% of the Part 7 INT frozen mean 8.715 s, which is 2.179 s and is noted in Disclosure 5). Equivalence not demonstrated. No demonstrated-equivalence claim is made for Part 7 contact duration: the TOST assessment reported here is the Part 5 member 4 result, recomputed under the registered whole-episode definition; see section 7 for the bound note.

Non-significance without demonstrated equivalence would be inconclusive, never a null. That case does not arise among the nine members: every member is either claimed under Holm or, for member 3, equivalent under TOST.

## 4. Secondary comparisons (no p-values)

### 4.1 INT vs each lesion and control configuration, frozen, paired by seed index

Differences are the configuration minus INT, with 95% bootstrap CIs. Secondary and descriptive only.

| Config | Peak E difference [95% CI] | Mean E difference [95% CI] |
|---|---|---|
| L-MN9 | minus 0.0234 [minus 0.0529, 0.0074] | minus 0.0998 [minus 0.3290, 0.1270] |
| L-GRN | minus 2.0443 [minus 2.0555, minus 2.0266] | minus 1.7550 [minus 1.8441, minus 1.6272] |
| C-MN9-1 | minus 0.0204 [minus 0.0474, 0.0055] | minus 0.1266 [minus 0.3555, 0.0853] |
| C-MN9-2 | minus 0.3374 [minus 0.3694, minus 0.3090] | minus 1.1711 [minus 1.2603, minus 1.0446] |
| C-MN9-3 | minus 0.1972 [minus 0.2250, minus 0.1685] | minus 1.0558 [minus 1.1649, minus 0.9132] |
| C-MN9-4 | minus 0.1567 [minus 0.1941, minus 0.1165] | minus 0.8103 [minus 1.0167, minus 0.5620] |
| C-MN9-5 | minus 0.0027 [minus 0.0297, 0.0220] | minus 0.0199 [minus 0.2265, 0.1690] |
| C-GRN-1 | minus 0.0802 [minus 0.1080, minus 0.0547] | minus 0.2845 [minus 0.5047, minus 0.0812] |
| C-GRN-2 | minus 1.0563 [minus 1.0857, minus 1.0257] | minus 1.4382 [minus 1.5252, minus 1.3147] |
| C-GRN-3 | minus 0.7434 [minus 0.7742, minus 0.7144] | minus 1.3301 [minus 1.4247, minus 1.1987] |
| C-GRN-4 | plus 0.0144 [0.0032, 0.0321] | plus 0.2282 [0.1380, 0.3586] |
| C-GRN-5 | minus 0.2895 [minus 0.3354, minus 0.2511] | minus 1.1611 [minus 1.2563, minus 1.0360] |

The paired-difference CIs for L-MN9, C-MN9-1 and C-MN9-5 include zero on both endpoints. C-GRN-4 sits above INT on both endpoints. The remaining controls sit below INT by amounts ranging from 0.08 to 1.06 rad on peak E.

### 4.2 Lesion comparisons, refit variant (secondary, no p-values)

- L-MN9 vs pooled C-MN9, peak E: difference plus 0.0058, 95% CI [minus 0.0073, 0.0181] (lesion mean 2.0468, pooled control mean 2.0410).
- L-MN9 vs pooled C-MN9, mean E: difference plus 0.0480, 95% CI [minus 0.0787, 0.1550] (lesion mean 1.7934, pooled control mean 1.7453).

The frozen separations (member 6 plus 0.1195, member 7 plus 0.5370) are not present under the refit variant: both refit CIs include zero and both point estimates are near zero. L-GRN has no refit variant.

### 4.3 Thresholded endpoints, lesion vs pooled controls, frozen (secondary, no p-values)

L-MN9 vs pooled C-MN9: contact duration 7.835 s vs 3.704 s, difference plus 4.131 [2.624, 5.461]; duty cycle 0.814 vs 0.377, difference plus 0.438 [0.259, 0.597]; longest continuous ON stretch 7.805 s vs 3.662 s, difference plus 4.143 [2.624, 5.475]; ignition 0.90 vs 0.58, difference plus 0.32 [0.14, 0.46]; contact occurrence 1.00 vs 0.68, difference plus 0.32 [0.27, 0.38]; contact onset fraction 0.8478 [0.8447, 0.8511] (20 of 20 episodes with contact) vs 0.8494 [0.8482, 0.8506] (68 of 100), difference minus 0.0016 [minus 0.0053, 0.0024]. The onset-fraction CIs here are bootstrapped by resampling the 20 seed strata with replacement (10,000 resamples, seed 20261128), keeping each stratum's lesion episode and five matched-by-seed control episodes together and recomputing each group's pooled mean over contact episodes only, not by the per-seed paired differences used for the other thresholded endpoints in this section: per-seed pairing cannot be applied as-is here, because the contact denominator varies by seed (C-MN9-2 has no contact episode at any seed, and C-MN9-3 and C-MN9-4 have contact at only some seeds), so the mean of per-seed differences would not equal the reported difference of the pooled means (it gives minus 0.0017 where the pooled difference is minus 0.0016). The difference CI comes from the same replicates, so the bootstrap stays centred on the reported difference exactly.

L-GRN vs pooled C-GRN: contact duration 0.000 s vs 3.225 s, difference minus 3.225 [minus 3.550, minus 2.886]; duty cycle 0.000 vs 0.335, difference minus 0.335 [minus 0.372, minus 0.295]; longest continuous ON stretch 0.000 s vs 3.213 s, difference minus 3.213 [minus 3.544, minus 2.866]; ignition 0.00 vs 0.38, difference minus 0.38 [minus 0.42, minus 0.34]; contact occurrence 0.00 vs 0.43, difference minus 0.43 [minus 0.46, minus 0.40]; contact onset fraction undefined for L-GRN (0 of 20 episodes with contact) vs 0.8517 [0.8494, 0.8540] (43 of 100). No difference is reported for this endpoint, since the lesion side is undefined. The pooled control CI uses the same seed-stratum resampling as the L-MN9 comparison above.

### 4.4 Extension onset latency (endpoint 5)

Onset latency is the number of chunks from t = 0 to onset, where onset is the first chunk of the first two-chunk run of E at or above 0.10 rad. Means are over episodes with onset only, with 95% bootstrap CIs; no-onset counts are out of 20. Secondary, unadjusted CIs, as registered for thresholded endpoints.

| Config | Frozen: mean onset (chunks) [95% CI] | Frozen: no-onset | Refit: mean onset (chunks) [95% CI] | Refit: no-onset |
|---|---|---|---|---|
| INT | 0.00 [0.00, 0.00] | 0/20 | no refit episodes | - |
| L-MN9 | 0.00 [0.00, 0.00] | 0/20 | 0.00 [0.00, 0.00] | 0/20 |
| L-GRN | none | 20/20 | no refit episodes | - |
| C-MN9-1 | 0.00 [0.00, 0.00] | 0/20 | 0.00 [0.00, 0.00] | 0/20 |
| C-MN9-2 | 0.00 [0.00, 0.00] | 0/20 | 0.00 [0.00, 0.00] | 0/20 |
| C-MN9-3 | 0.00 [0.00, 0.00] | 0/20 | 0.00 [0.00, 0.00] | 0/20 |
| C-MN9-4 | 0.00 [0.00, 0.00] | 0/20 | 0.00 [0.00, 0.00] | 0/20 |
| C-MN9-5 | 0.00 [0.00, 0.00] | 0/20 | 0.00 [0.00, 0.00] | 0/20 |
| C-GRN-1 | 0.00 [0.00, 0.00] | 0/20 | 0.00 [0.00, 0.00] | 0/20 |
| C-GRN-2 | 0.25 [0.10, 0.45] | 0/20 | 0.00 [0.00, 0.00] | 0/20 |
| C-GRN-3 | 0.05 [0.00, 0.15] | 0/20 | 0.00 [0.00, 0.00] | 0/20 |
| C-GRN-4 | 0.00 [0.00, 0.00] | 0/20 | 0.00 [0.00, 0.00] | 0/20 |
| C-GRN-5 | 0.00 [0.00, 0.00] | 0/20 | 0.00 [0.00, 0.00] | 0/20 |

The endpoint sits at its floor almost everywhere. The ignition drive is scripted on from chunk 0, so E crosses the 0.10 rad threshold in the first chunk in every episode that extends at all: onset is chunk 0 in 454 of the 480 episodes. The only departures are C-GRN-2 frozen (5 episodes at chunk 1, 15 at chunk 0) and C-GRN-3 frozen (1 episode at chunk 1, 19 at chunk 0). Only L-GRN, with exactly zero extension in all 20 frozen episodes, has no onset at all (20/20 no-onset, mean none). I cross-checked 9 episodes against the raw body logs by hand and the values match.

## 5. Frozen vs refit gaps

Gap is refit minus frozen, paired by configuration, with 95% bootstrap CIs. Each variant's mean is bootstrapped independently (10,000 resamples, seed 20261128); no per-seed pairing is used, because the two variants run under different seeds. The gap is not a family member and carries no permutation p-value. No TOST claim about any gap is made here. INT and L-GRN have no gap: INT has no refit evaluation episodes and L-GRN ran none.

| Config | Peak E gap [95% CI] | Mean E gap [95% CI] (section 6 definition, chunks 0 to 59) |
|---|---|---|
| L-MN9 | plus 0.0259 [minus 0.0013, 0.0553] | plus 0.1382 [minus 0.0609, 0.3491] |
| C-MN9-1 | plus 0.0188 [minus 0.0057, 0.0461] | plus 0.1587 [minus 0.0097, 0.3531] |
| C-MN9-2 | plus 0.3442 [0.3144, 0.3763] | plus 1.2256 [1.1823, 1.2564] |
| C-MN9-3 | plus 0.1723 [0.1408, 0.2024] | plus 0.8918 [0.6859, 1.0755] |
| C-MN9-4 | plus 0.1515 [0.1129, 0.1876] | plus 0.7487 [0.5077, 0.9684] |
| C-MN9-5 | plus 0.0110 [minus 0.0054, 0.0349] | plus 0.1107 [minus 0.0114, 0.2821] |
| C-GRN-1 | plus 0.0777 [0.0468, 0.1091] | plus 0.3172 [0.0747, 0.5536] |
| C-GRN-2 | plus 0.9306 [0.8659, 0.9909] | plus 0.5970 [0.4148, 0.8053] |
| C-GRN-3 | plus 0.6795 [0.6320, 0.7267] | plus 0.5090 [0.3843, 0.6497] |
| C-GRN-4 | minus 0.0116 [minus 0.0213, minus 0.0040] | minus 0.1338 [minus 0.1512, minus 0.1163] |
| C-GRN-5 | plus 0.2261 [0.1760, 0.2808] | plus 0.5230 [0.3337, 0.7261] |

I recomputed these gaps myself from the episode data and checked them against the refit report. Peak E gap point estimates match the refit report exactly (maximum absolute difference 0.0000 at reported precision across all 11 configurations). The peak E gap CIs do not agree with the refit report's CIs to the same tolerance (maximum absolute difference 0.0057 rad), because the refit report's CIs pair episodes by index while these CIs resample each variant independently; the difference is the construction change, not a discrepancy. The refit report's 100-chunk mean E values are superseded for registered comparisons: the section 6 definition (chunks 0 to 59) governs every comparison in this report, and the refit report remains a verification record for the per-episode values, not a source of registered means. The mean E gaps differ from the refit report's mean E gaps, and the reason is a definition difference, not a discrepancy: the refit report defined mean E over all 100 chunks, while section 6 defines it over chunks 0 to 59 and this analysis uses the section 6 definition. I confirmed the definitional account exactly: recomputing the 100-chunk mean E per episode from the raw body logs reproduces the refit report's per-episode values with maximum absolute difference 0.0 in every configuration. The two definitions differ in a direction that depends on contact. Where contact persists into the tail, the tail chunks hold E near its peak, so the section 6 mean (chunks 0 to 59) is lower than the 100-chunk mean: C-GRN-4 frozen, section 6 mean 1.9832 against 100-chunk mean 2.0059. Where contact does not persist, the tail sits near zero and drags the 100-chunk mean down, so the section 6 mean is higher: C-MN9-2 frozen, section 6 mean 0.5839 against 100-chunk mean 0.3503, with 0/20 contact.

The gaps are uneven across configurations. C-MN9-2, C-GRN-2 and C-GRN-3 move the most on peak E (plus 0.3442, plus 0.9306, plus 0.6795); C-GRN-4 moves slightly down on both endpoints (peak minus 0.0116, mean minus 0.1338). Contact counts move the same way as the gaps: frozen 0/20 vs refit 20/20 for C-MN9-2, and frozen 0/20 vs refit 18/20 for C-GRN-2 and C-GRN-3.

## 6. Materiality bands, INT frozen

- M1, contact onset fraction: INT frozen mean 0.8492, 95% CI [0.8468, 0.8515], over the 20 episodes with contact (per-episode range 0.8392 to 0.8584), band [0.787, 0.887]. Inside.
- M2 analogue, rate-to-extension table (an unregistered operationalisation of the registered M2 band, applied here to the INT frozen steady window): for the INT frozen steady window (chunks 50 to 59), mean E minus the table value at the window mean pooled rate is minus 0.0945 rad on average, band plus or minus 0.10 rad. The mean is inside the band, but 11 of the 20 episodes fall outside it, and all 20 differences are negative (range minus 0.1784 to minus 0.0000). The table over-predicts achieved E in every INT episode, by about 4 percent on average, the same direction and size as the characterisation M2 offset.
- M3, peak E under sustained full drive (arm (b)): characterisation arm (b) mean 2.030, 95% CI [2.016, 2.043], against the prediction 2.1746 rad (E_max, 0.7695 of the raw published extremes, 2.8258 rad), band [2.0746, 2.2746]. Outside, below the band. I recomputed the arm (b) mean and CI from the raw logs as 2.0300 [2.0166, 2.0428] (bootstrap seed 20261128), agreeing with the characterisation report to 0.001 rad. The Part 7 INT frozen result (arm (a), mean peak E 2.0443) does not assess M3: M3 is defined on arm (b), and Part 7 ran arm (a) configurations only. The discrepancy stands as recorded in the characterisation report; no band, constant or seed was adjusted.
- M4, MN9 rates: INT frozen L 89.23 Hz against reference 92.57, band [69.43, 115.71]. Inside. R 60.92 Hz against reference 62.40, band [46.80, 78.00]. Inside.
- M5, estimator convergence: assessed in the characterisation report on arm (b) (mean per-chunk relative gap 0.025, 95th percentile 0.060, maximum 0.122; 3 of 800 chunks above the 0.10 band; inside on the mean). Part 7 uses the same frozen decoder and ran arm (a) configurations only, so M5 is not re-assessed here; the characterisation assessment stands as the estimator check.
- M6, contact force magnitudes: no band by registration, diagnostic only. No force claim is made anywhere in this report.
- M7, settle-invalid episodes: 0 invalid in 260 frozen episodes and 0 invalid in 220 refit episodes. No arm pauses.

## 7. Points I am flagging for the panel

I did not decide these silently. Each is a place where the preregistration leaves room, or where two registered readings sit side by side.

(a) Bootstrap resampling unit for the lesion comparisons. The preregistration registers the TOST bounds and the 90% CI rule, and it registers the permutation's stratification, but it does not name the bootstrap resampling unit for the unpaired lesion comparison. I resampled per-seed differences d_j, where d_j equals the lesion value at seed j minus the mean of the five matched controls at seed j, which is the same seed-stratum unit the permutation uses. The mean of d_j equals the lesion mean minus the pooled control mean exactly. A different resampling unit (for example resampling all 100 control episodes independently) would give somewhat different CI widths. The contact-onset-fraction pooled comparison in section 4.3 is the one exception to per-seed paired differences: its pooled means and difference are bootstrapped by resampling the 20 seed strata with replacement, keeping each stratum's lesion episode and five matched-by-seed control episodes together and recomputing each group's pooled mean over contact episodes only, because per-seed pairing cannot be applied as-is to an endpoint defined only on contact episodes (the mean of per-seed differences would not equal the reported difference of the pooled means); see section 4.3. A second bootstrap point is disclosed as Disclosure (10): the analysis reuses seed 20261128, which the preregistration allocates to the rung ratio bootstrap, and the panel is to settle how that reuse is handled.

(b) TOST bounds, code vs rule. The code hardcodes TOST_BOUNDS peak E 0.44, mean E 0.22, contact duration 1.2 s. Those do not equal plus or minus 25% of the Part 7 INT frozen means (peak E 0.5110750, mean E 0.4387425). The preregistration registers the rule, so rule-based bounds govern and were used for every TOST result in this report. The code needs a hashed amendment before reuse. The contact-duration bound needs a separate note, in section 8.

(c) Member 6 holds two registered readings at once (section 3.2): the difference is claimed under Holm, and equivalence is demonstrated under the registered TOST bound. Both follow from the rules as written. The panel should say explicitly whether that combination is the intended reading, or whether the TOST bound for E endpoints needs revisiting before any conclusion is drawn from member 6.

(d) Per-set reversals. The pooled L-MN9 peak E difference reverses against 2 of 5 sets and the mean E difference against 1 of 5. The registered set-dependence threshold (a majority, 3 or more) is not met, so I report the pooled values as registered. But the pooled difference is carried by particular sets (C-MN9-2 and C-MN9-3 on both endpoints), and the two MN9 control sets that sit closest to INT (C-MN9-1 and C-MN9-5) both sit slightly above the lesion on peak E.

(e) Control heterogeneity. The pooled control means average over sets that behave very differently under the frozen decoder. The most extreme case is the GRN family: C-GRN-4 exceeds INT on both primary endpoints while C-GRN-2 and C-GRN-3 show no contact at all. Any reading of the pooled L-GRN comparison should carry that spread with it.

(f) Mean E definition. The refit report's mean E gaps use the 100-chunk mean; this analysis uses the section 6 definition (chunks 0 to 59). Both are computed and checked exactly (section 5). The gap table in this report is the section 6 one. The refit report's 100-chunk mean E values are superseded for registered comparisons; the section 6 definition governs, and the refit report remains a verification record.

(g) The refit-variant lesion comparisons (section 4.2) are secondary and carry no p-values, as registered. Their CIs include zero on both endpoints. Whether that erases the frozen separation is a conclusions question for the panel, not a result I state here.

## 8. Disclosures

(1) Matched-control fallback. Both families exhausted their streams: the L-MN9 stream (5701 to 5749, 49 draws) passed 2 sets through the screen, and the L-GRN stream (5750 to 5799, 50 draws) passed 0 sets. Under the preregistration section 8.1 fallback, the five lowest-distance drawn sets were used in each family. No tolerance was widened. The fallback was applied in both families, and it is disclosed here as registered. The achieved imbalance, per set, is recorded in the frozen artefact src/closed_loop/matched_controls.json (SHA-256 47581980da469f6f4010bdba55869679efd39ddf1d3ce224f37e39c0f37cf37b). L-MN9 target: size 2, mean in-degree 235.5, mean out-degree 79.0, excitatory fraction 1.00, mean baseline rate 77.48 Hz. The five used sets (sub-seeds 5701 to 5705, distances 2.127, 2.815, 3.070, 3.281, 3.811) fail the out-degree plus or minus 25% tolerance in four of five: out-degree 141.0 (plus 78%), 154.5 (plus 96%), 159.5 (plus 102%) and 111.5 (plus 41%) against the target 79.0; C-MN9-3 also fails in-degree at 301.0 (plus 28%); only C-MN9-5 (out-degree 70.0, minus 11%) passes all checks. The other passing set (sub-seed 5728, distance 7.108) was not used, because the fallback takes the five lowest-distance sets. L-GRN target: size 21, mean in-degree 33.19, mean out-degree 73.67, excitatory fraction 1.00, mean baseline rate 196.18 Hz. The five used sets (sub-seeds 5750 to 5754, distances 33.717, 46.212, 50.981, 55.726, 59.398) fail all four tolerance checks: mean in-degree 195.2 to 272.3 (about 6 to 8 times the target), mean out-degree 139.0 to 206.5 (plus 89% to plus 180%), excitatory fraction 0.43 to 0.62 against 1.00, mean baseline rate 49.17 to 113.33 Hz (minus 42% to minus 75%) against 196.18 Hz. Two registered limitations travel with any reading of these comparisons: neuropil and anatomical matching was not feasible, so no control set is matched on location; and downstream influence is only proxied by out-synapse totals and out-degree, not measured directly.

(2) Intact dropout baseline. In the Part 5 characterisation, contact persisted to the end of the episode in 18 of 20 intact arm (a) episodes (2/20 dropout). In this Part 7 INT frozen arm, contact persisted to the end in 18 of 20 episodes as well (seeds 5216 and 5217 dropped out early, last ON chunk 25 and 32). The 2/20 baseline reproduces.

(3) E is treated as measured, not table-predicted. The rate-to-extension table over-predicts achieved E by about 4 percent on average (M2 analogue, section 6: mean difference minus 0.0945 rad, all 20 INT episodes negative). Every E value in this report is the measured E from the body log.

(4) M3 stays a named discrepancy, assessed on arm (b). The characterisation arm (b) mean peak E is 2.030, 95% CI [2.016, 2.043], against the M3 prediction 2.1746 rad (E_max, 0.7695 of the raw published extremes, 2.8258 rad) and band [2.0746, 2.2746]: outside, below the band. The Part 7 INT frozen result does not assess M3, since M3 is defined on arm (b) and Part 7 ran arm (a) configurations only. The shortfall stands as recorded in the characterisation report; no band, constant or seed was adjusted.

(5) TOST contact-duration bound note. The code's TOST_BOUNDS contact-duration value of 1.2 s is now stricter than the registered plus or minus 25% rule on the corrected whole-episode definition. On the characterisation arm (a) mean of 8.995 s, the registered rule gives 2.249 s (2.24875 s exact), so 1.2 s is about 13% of the mean rather than 25%. On the Part 7 INT frozen mean of 8.715 s the rule gives 2.179 s. No demonstrated-equivalence claim is made for Part 7 contact duration, so the bound choice changes no equivalence result stated here, but the panel should settle which bound governs before any demonstrated-equivalence claim about contact duration is made at the gate. The TOST assessment reported in section 3.2 is the Part 5 member 4 result, recomputed here; it states equivalence is not demonstrated, it does not claim demonstrated equivalence.

(6) L-MN9 reading note. block_output zeroes outgoing synaptic weights only. MN9 keeps spiking, and the decoder reads MN9 spikes directly from the spike monitor, not through synapses, so an L-MN9 lesion does not abolish extension by itself. The synapse count in the brain worker log is the measure the lesion took effect (158 outgoing synapses zeroed for L-MN9 in every phase), not the MN9 spike counts. Read the L-MN9 episodes with this in mind: frozen L-MN9 MN9 rates are L 84.19 Hz and R 56.16 Hz, close to INT, and contact occurred in 20 of 20 episodes.

(7) Section 8.2 prediction failure. The preregistration expected L-MN9's refit to be rejected, stating its estimator input is identically zero under the lesion so its calibration counterpart yields r_hi^X equal to 0 by construction. That prediction is wrong under the implemented mechanism: block_output zeroes outgoing weights only, MN9 keeps spiking, and the decoder reads MN9 spikes directly. The measured r_hi^L-MN9 is 168.2958659350477 Hz, not degenerate, and L-MN9 ran a full refit evaluation (20 episodes, seeds 5300 to 5319). L-GRN was rejected at 0.0 Hz as expected, and ran no refit evaluation episodes. The degenerate rule itself is mechanical and unchanged: it fires only on a measured r_hi^X at or below 15 Hz.

(8) Seed 5515 void anomaly. In the refit calibration ledger, seed 5515 (calibration C-GRN-5) has two attempt-1 entries for the same void path, refit_void/calibration/C-GRN-5/seed5515_attempt1. The void-naming code reset its attempt counter on each restart and deleted an existing void directory, so the second void overwrote the first void's files. The first void's partial files are unrecoverable. The completed episode for seed 5515 is unaffected, and no other completed episode is affected. The bug was fixed during the run (attempt numbers now start after every void already recorded for that seed, and an existing void directory is never deleted); the fix was verified working by the clean seed 5316 evaluation void.

(9) Six stalls during the refit phase. Five VM restarts (about 06:16, 08:25, 10:16, 12:20 and 17:36 WAT on 28 Nov 2026) and one service restart (about 07:24 WAT on 28 Nov 2026, runner death with no reboot). No completed episode was lost in any stall; each stall was resumed from the next episode, with the incomplete attempt preserved as a void. The refit phase completed 120 of 120 calibration episodes and 220 of 220 evaluation episodes, all VALID.

(10) Bootstrap seed reuse. The analysis uses bootstrap seed 20261128 for its endpoint CIs, gap CIs and onset-fraction CIs (the script's GAP_SEED). The frozen preregistration section 7 allocates 20261128 as the rung ratio bootstrap seed and states that no seed is used by more than one purpose, so this reuse is a deviation from the stated allocation. I declare it here as an explicit registry exception rather than leaving it in the script alone. The seed was fixed in the analysis script before the script was first run, and it has not changed since: the first version of this report already cites it, and the script still carries it. It does not by itself make the reported estimates numerically wrong: 20261128 is an analysis RNG seed (bootstrap resampling), not an episode seed, so it collides with no episode stream. How it is handled is for the panel to settle: if the panel requires a new uniquely allocated analysis seed, that seed is registered before any affected bootstrap calculation is rerun, the existing results are retained, and any rerun is identified as an amendment. I have not picked a new seed and I have not rerun any interval under a different seed.

## 9. Scope

These results are read inside the preregistration section 11 boundaries, which travel with every claim. Feeding here is demonstrated on a raised substrate with the neck joints held at their settled values. The sensory feedback is constructed, built from physical contact, not biological gustatory transduction. Extension is a decoder-mapped, servo-limited model output (E_max is 2.1746 rad, 0.7695 of the raw published extremes, 2.8258 rad), not independent evidence that the wiring produced the movement. Neuropil matching was not feasible, so any E-Pathway interpretation is restricted to the matched features of section 8.1. No E-Total claim, no E-Baseline claim and no missing brain-only ladder claim follows from these Part 7 results. Graded endpoints are not feeding claims: a separation on graded endpoints is worded as successful feeding only when the contact endpoints also show it, and where contact floors at zero, reports say the loop's extension response changed.

## 10. Amendment pass 1

Amendment Pass 1, 28 Nov 2026, answering Reviewer 3 (seven items) and Reviewer 2 (three items), both REQUIRE CHANGES on the version at commit dc11df5. Each change below states what changed and why. No episode data changed. No previously reported number changed value, except the M3 assessment, which now rests on arm (b) instead of the INT arm (a) result.

1. M3 (Reviewer 3 item 1): the section 6 M3 line and Disclosure 4 now assess M3 on the characterisation arm (b) result (mean peak E 2.030, 95% CI [2.016, 2.043]), which is the arm M3 is defined on. The previous version wrongly compared the Part 7 INT arm (a) result against the M3 band.
2. Mean E example (Reviewer 3 item 2): the section 5 explanation of the two mean E definitions now gives the direction right in both cases, with C-GRN-4 (1.9832 vs 2.0059) where contact persists into the tail and C-MN9-2 (0.5839 vs 0.3503, 0/20 contact) where it does not. The previous example used C-MN9-2 for the wrong direction.
3. Onset latency (Reviewer 3 item 3): section 6 endpoint 5 is now reported, in new section 4.4, with means, 95% CIs and no-onset counts for every frozen and refit configuration. It was missing from the first version even though the per-episode values were already in the machine-readable record.
4. Permutation audit trail (Reviewer 3 item 4): section 1 now states the sign-flip construction for members 1 to 5 and that paired-comparison bootstraps resample seed pairs, and names the per-member audit fields in the JSON. The JSON now records the NumPy version (1.26.4) and the RNG (numpy default_rng, PCG64), and the four lesion members now carry their extreme counts (7, 0, 0, 0), which reproduce their p-values exactly. The JSON's M3 entry now records the arm (b) assessment; it previously recorded the INT frozen value against the M3 band.
5. Matched-control imbalance (Reviewer 3 item 5): Disclosure 1 now quantifies the achieved per-set imbalance on the registered matching features, with a precise reference to the frozen artefact and its SHA-256, and states the neuropil and downstream-proxy limitations.
6. Contact-duration TOST wording (Reviewer 3 item 6): Disclosure 5 and the section 3.2 member 4 bullet now say no demonstrated-equivalence claim is made for Part 7 contact duration, instead of saying no TOST claim is made. Section 3.2 reports a TOST assessment for member 4, so the old wording was inaccurate.
7. Scope (Reviewer 3 item 7): new section 9 carries the preregistration section 11 standing statements that govern these results.
8. Member 6 Holm value (Reviewer 2 item 1): the value 0.0016 is unchanged; it is correct. Section 3 now states the exact Holm ordering (seven members at 1/10001 in ranks 1 to 7, member 6 at rank 8 with multiplier 2, member 3 at rank 9 with multiplier 1) and the running-maximum step, so the arithmetic is checkable.
9. MN9 total column (Reviewer 2 item 2): the MN9 total column is removed from the sections 2.1 and 2.2 tables. Preregistration section 6 item 3 says MN9 rates are never pooled in any endpoint or figure, with the single registered exception of endpoint 4's suppression ratio, and the column was a pooled rate in an endpoint table. No report text cited a total value.
10. Member 4 TOST baseline (Reviewer 2 item 3): section 3.2 now states explicitly that the plus or minus 2.24875 s bound is 25% of the characterisation arm (a) mean 8.995 s, because member 4 is the Part 5 member recomputed here, and that it is distinct from 25% of the Part 7 INT frozen mean 8.715 s (2.179 s).

## 11. Amendment pass 2

Amendment Pass 2, 28 Nov 2026, answering Reviewer 3's two new items on the version at commit b3b6f34, which Reviewer 2 passed. Each change below states what changed and why. No episode data changed. No previously reported number changed value; the contact-onset-fraction CIs are new numbers, added where only point estimates stood before.

1. Contact-onset-fraction CIs (Reviewer 3 item 8): sections 2.1 and 2.2 now carry 95% bootstrap CIs for contact onset fraction (10,000 resamples, seed 20261128, the same method as the other endpoint CIs), bootstrapped over episodes with contact only, with the denominator n stated in each cell; configurations with no contact episode stay "none" with no CI. Section 4.3 now carries the pooled CIs and the difference CI for the L-MN9 comparison (minus 0.0016 [minus 0.0050, 0.0021]). The difference CI is bootstrapped as the difference of the two contact-episode means, not by per-seed paired differences: the contact denominator varies by seed, so the mean of per-seed differences would not equal the reported difference of the pooled means. The JSON now records these CIs in a new step, onset_fraction_cis, and no other JSON value changed.
2. E-max fraction (Reviewer 3 item 9): every E-max citation now carries the registered 0.7695 qualification. Section 1 states the convention (E_max is 2.1746 rad at every citation, 0.7695 of the raw published extremes, 2.8258 rad), the section 6 M3 line and Disclosure 4 restate the fraction at the prediction, and section 9 Scope restates it in the servo-limited sentence. The E-max value and the M3 band are unchanged.

## 12. Amendment pass 3

Amendment Pass 3, 28 Nov 2026, answering Reviewer 3's two new items on the version at commit a535c63. Each change below states what changed and why. No episode data changed. No previously reported number changed value except the three recomputed pooled contact-onset-fraction CIs, whose old and new values are stated below.

1. Pooled onset-fraction CIs (Reviewer 3 item 10): the pooled control CIs and the L-MN9 difference CI in section 4.3 are now bootstrapped by resampling the 20 seed strata with replacement, keeping each stratum's lesion episode and five matched-by-seed control episodes together and recomputing each group's pooled mean over contact episodes only. The Pass 2 construction resampled the pooled contact episodes independently, which treated same-seed episodes as independent and broke the registered independent unit. The pooled C-MN9 control CI moves from [0.8479, 0.8508] to [0.8482, 0.8506]; the L-MN9 difference CI moves from [minus 0.0050, 0.0021] to [minus 0.0053, 0.0024]; the pooled C-GRN control CI moves from [0.8493, 0.8543] to [0.8494, 0.8540]. The point estimates and the individual-configuration CIs in sections 2.1 and 2.2 are unchanged. The JSON's pooled_frozen step records the new values; the only other change in the record is a 1e-16 floating-point rounding difference in the pooled C-GRN mean (0.8517 at reported precision either way).
2. Bootstrap seed reuse (Reviewer 3 item 11): new Disclosure (10) states plainly that the analysis uses bootstrap seed 20261128, which the preregistration allocates to the rung ratio bootstrap, and that the panel is to settle how the reuse is handled. I have not picked a new seed and I have not rerun any interval under a different seed.

## 13. Amendment pass 4

Amendment Pass 4, 29 Nov 2026, answering Reviewer 1's remaining items on the version at commit 663a1ab, which Reviewers 2 and 3 passed. Reviewer 1 reviewed the original version at commit dc11df5; three of his nine items were already fixed in Passes 1 to 3 (onset latency in section 4.4, the mean-E example in section 5, the imbalance record in Disclosure 1). Each change below states what changed and why. No episode data changed. No previously reported number changed value except the 22 frozen-vs-refit gap CIs, recomputed as stated below; the gap point estimates are unchanged.

1. Gap CIs (Reviewer 1 item 4): the 22 gap CIs in section 5 are now bootstrapped by independent resampling within each variant (the frozen mean and the refit mean resampled separately, 10,000 resamples, seed 20261128, spawned streams), with no per-seed pairing. The previous construction paired episodes by index across the two seed blocks, which the registration does not license: section 8.3 registers the gap as paired by configuration. Section 5 now says paired by configuration. The point estimates are unchanged (mean of differences equals difference of means, to 1e-15). The CIs moved by at most 0.0230 rad at any endpoint (L-MN9 mean E lower bound, from minus 0.0379 to minus 0.0609); the largest peak E move is 0.0056 rad (L-MN9 lower bound, from 0.0043 to minus 0.0013). The peak E gap CIs now differ from the refit report's index-paired CIs by at most 0.0057 rad, which is the construction change, not a discrepancy. The JSON records the new values and the construction (gap_bootstrap field); the point-estimate field is renamed gap_refit_minus_frozen.
2. Seed timing and section 1 qualification (Reviewer 1 item 1): section 1 no longer says statistics follow section 7 exactly; it names the 20261128 reuse as the one disclosed exception (Disclosure 10). Disclosure (10) now declares the reuse as an explicit registry exception and states the seed was fixed in the analysis script before its first run and has not changed since.
3. Script hash and code amendment (Reviewer 1 item 2): section 1 now cites the SHA-256 of work/part7_analysis.py. Section 7(b) now states the frozen code's hardcoded TOST_BOUNDS need a hashed amendment before reuse.
4. Refit 100-chunk mean E status (Reviewer 1 item 5, second half): section 5 and section 7(f) now state the refit report's 100-chunk mean E values are superseded for registered comparisons; the section 6 definition governs; the refit report remains a verification record.
5. M5 and M6 (Reviewer 1 item 7): section 6 now carries M5 (the characterisation assessment stands; not re-assessed in Part 7, which uses the same frozen decoder and ran arm (a) configurations only) and M6 (diagnostic-only, no band, no force claim made). The M2 analogue is now labelled as an unregistered operationalisation of the registered M2 band.
6. Section 4.1 wording (Reviewer 1 item 8): the summary sentence now names L-MN9, C-MN9-1 and C-MN9-5 as sitting within the INT interval on both endpoints, and the remaining controls as sitting below INT by 0.08 to 1.06 rad on peak E. The previous sentence wrongly included C-MN9-1 and C-MN9-5 among the controls sitting below INT and gave the range from 0.02.
7. Member 6 wording (Reviewer 1 item 9): the section 3.2 member 6 bullet now says the sharp null is rejected at Holm-adjusted p = 0.0016, instead of saying the difference from zero is real by the permutation test.
8. TOST bounds unrounded (Reviewer 1 verification note): section 1, section 3.2 and section 7(b) now state the bounds unrounded (peak E 0.5110750 rad, mean E 0.4387425 rad), computed from the unrounded INT frozen means (2.0443001 and 1.7549701 rad). The script used these exact bounds for every TOST assessment all along; the report had printed the rounded forms 0.5111 and 0.4387. No TOST outcome changes: member 6 stays equivalent on peak E, member 7 stays not equivalent on mean E, and members 3, 8 and 9 are unchanged.

## 14. Amendment pass 5

Amendment Pass 5, 29 Nov 2026, answering Reviewer 3's one remaining item on the version at commit 4361a8d, which Reviewer 2 passed. The change below states what changed and why. No episode data changed. No previously reported number changed value.

1. Section 4.1 wording (Reviewer 3 item 12): the summary sentence now reads: "The paired-difference CIs for L-MN9, C-MN9-1 and C-MN9-5 include zero on both endpoints. C-GRN-4 sits above INT on both endpoints. The remaining controls sit below INT by amounts ranging from 0.08 to 1.06 rad on peak E." The previous sentence read: "L-MN9, C-MN9-1 and C-MN9-5 sit within the INT interval on both endpoints (their CIs include zero). C-GRN-4 sits above INT on both endpoints. The remaining controls sit below INT by amounts ranging from 0.08 to 1.06 rad on peak E." The old phrasing could be read as saying the three point estimates lie inside the INT arm's own confidence interval, but the frozen peak-E means for L-MN9 (2.0209) and C-MN9-1 (2.0239) sit below the INT peak-E CI [2.0266, 2.0555]; the new phrasing states the statistical basis plainly, that the paired-difference CIs include zero. The classification is unchanged: the paired-difference CIs for those three configurations include zero on both endpoints. His suggested merged wording was not adopted as written, because calling the other controls below INT would misclassify C-GRN-4, which sits above INT on both endpoints, so the C-GRN-4 sentence stays as its own sentence.

## 15. Conclusions

These conclusions stay inside the preregistration section 11 permitted wording. Every claim below carries the section 11 standing statements with it: feeding here is on a raised substrate with the neck held; the sensory signal is constructed from physical contact, not biological transduction; extension is a decoder-mapped, servo-limited model output (E_max 2.1746 rad, 0.7695 of the raw published extremes), not independent evidence that the wiring produced the movement; and no claim below is an E-Total claim, an E-Baseline claim, or a claim about the missing brain-only ladder. The lesion comparison intervals resample the per-seed differences d_j, the same seed-stratum unit the permutation uses (section 7(a)).

### What closing the loop did

Closing the loop changed the feeding outcome under this encoder, decoder and body: contact-sustained drive maintained extension after the scripted window ended. The closed loop held contact for 3.49 s longer than the open loop on the whole-episode definition (member 4, 95% CI [2.75, 3.91]). Peak extension between closed and open did not separate: member 3 is equivalent under the registered TOST bound. So the loop's demonstrated effect is on sustained contact and duration, not on peak extension. Against the no-drive control, the closed loop's peak and mean extension exceeded silence by 2.04 rad and 1.79 rad (members 1 and 2), which is the system responding to drive, not a closed-versus-open finding. Class E1 + D. No topology wording follows from this.

### Bitter suppression

Bitter drive suppressed the sugar response in the embodied loop, through the brain's response to the bitter GRN drive; the decoder contains no bitter path. The suppression ratio is 0.121, 95% CI [0.116, 0.127]. This result is OUTSIDE THE VALIDATED ENVELOPE (arm (d)) and is labelled so wherever it is reported.

### MN9: a separation that is decoder-dependent and control-driven

Blocking MN9's output changed peak E and mean E beyond its matched controls on the frozen decoder: peak E plus 0.1195 rad, 95% CI [0.0850, 0.1500], Holm-adjusted p = 0.0016; mean E plus 0.5370 rad, 95% CI [0.3395, 0.7088], Holm-adjusted p = 0.0009. The E-Pathway wording for this finding is: under this encoder, decoder and body, blocking MN9's output changed peak E and mean E beyond its matched controls, on the matched features of section 8.1; neuropil matching was not feasible and the interpretation is restricted accordingly.

Three qualifications travel with that wording, and they change what it means. First, the separation exists because the controls fall below the intact result, not because the lesion raised extension: the lesion sits near intact on both endpoints (peak E 2.0209 against intact 2.0443; mean E 1.6552 against intact 1.7550), while the pooled control mean is pulled down by two sets that fall far below intact. This must never be read as the lesion improving extension. Second, the pooled difference is carried by two of the five control sets (C-MN9-2 and C-MN9-3); against the two sets closest to intact (C-MN9-1 and C-MN9-5) the lesion sits slightly below them on peak E. Third, the control sets fail the matching tolerances in four of five on out-degree, so this is a difference from the fallback control distributions, not a clean pathway-specific effect.

The peak E finding also holds two readings at once: the difference is claimed under Holm, and it is also equivalent under the registered TOST bound (90% CI [0.0908, 0.1454] inside plus or minus 0.5110750 rad). Both follow from the rules as written. The equivalence here is between the lesion and its matched controls, not between the intact configuration and a null, so it carries no intact-versus-null consequence.

Under the refit decoder the separation is gone. The refit peak E difference is plus 0.0058, 95% CI [minus 0.0073, 0.0181], and the refit mean E difference is plus 0.0480, 95% CI [minus 0.0787, 0.1550]. Both refit intervals include zero and both exclude the frozen point estimates, so the separation is decoder-dependent: a decoder refit per condition under the identical registered fitting rule removed it. This erases the frozen separation; it does not invalidate the frozen result, which stands as a frozen-decoder finding.

### GRN: the lesion took effect; no pathway claim follows

Blocking GRN's output removed the only input, and extension is exactly zero on every endpoint in all 20 episodes: peak E 0.0000, mean E 0.0000, MN9 rates 0.00 Hz on both sides, no contact, no ignition. The pooled differences are large (peak E minus 1.6133, mean E minus 0.9578, both claimed under Holm), but they are a check that the lesion took effect, not a result about the pathway's role in feeding. The loop depends on that input; nothing here says how the pathway is organised. The control sets for this family fail all four matching tolerances, so the pooled comparison is against the fallback distributions in any case.

### What is not claimed

The M3 band is outside: the sustained full-drive mean peak E is 2.030 rad against the prediction 2.1746 rad. That discrepancy stands, unadjusted. The preregistration expected the MN9 refit to be rejected; it was not (measured r_hi 168.30 Hz), because the lesion zeroes outgoing weights only while the decoder reads MN9 spikes directly. The decoder's fitted threshold therefore stands for MN9, and only GRN was rejected at 0.0 Hz, as expected.

Four of the five section 8.6 obligations that must accompany this headline are absent, and I record them here: the encoder sensitivity grid was never run; the RQ-P1 parameter sensitivity was never run; the RQ-P2 sign-uncertainty Monte Carlo was never run; and no RQ-P6 animal-data case exists. The fifth, compute reporting, is reported: 600 episodes, mean wall clock 113.86 seconds per 10-second episode, 11.39 seconds of wall clock per 1 second of biological time. This headline is therefore not Core-A-complete. The bootstrap seed reuse stands as disclosed in Disclosure 10; no new seed was picked and no interval was rerun under a different seed.
