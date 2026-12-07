# Part 7b walk/halt: analysis

Status: analysis complete, 4 Dec 2026, revised 7 Dec 2026 to add the remaining endpoints and the scoping statements. This report states the results of the Part 7b walk/halt experiment, run under the frozen preregistration docs/walk_halt_preregistration.md (tag part7b-prereg-v1, commit cd21efb, SHA-256 19d7021bfdf7e643f0b77c2dec253ad1d6248c9af27838541d1c017ec78a02d6).

What I analysed: 200 episodes, all VALID, 0 invalid, invalid rate 0.0. Characterisation arms (a), (b) and (c), seeds 8000 to 8019, 20 episodes each. Intervention configurations INT, L-aDN and C-aDN-1 to C-aDN-5, seeds 8100 to 8119 shared, 20 episodes each. The run set finished 4 Dec 2026 at about 04:21 WAT after thirteen VM restarts, each resumed from the checkpoint with nothing lost. No new episodes were run for this analysis and no results files were modified.

## 1. How I ran the analysis

I used src/closed_loop/analysis_7b.py, the script built and verified against the frozen text before any episode ran. Its self-test passes (61 checks), re-run on 4 Dec 2026 before it touched these outputs. I ran it through src/closed_loop/run_analysis_7b.py, which loads all 200 episodes, computes the section 6 endpoints, the section 6.1 halt measurement on arm (a), the section 8.1 anchor check, sustained walking, the section 7 six-member Holm family with the lesion members, and the precision projection. The machine-readable record is results/closed_loop/part7b/analysis_7b_report.json.

Statistics follow preregistration section 7. Percentile bootstrap, 10,000 resamples, 95% intervals, alpha 0.05. Permutation p-values with B = 10,000 and the sign-flip construction per family member; the smallest p this construction can report is 1/10,001, about 0.0001. Holm across the six-member family. TOST uses the 90% CI within plus or minus 25% of the intact-condition mean. A difference is claimed only where the Holm-adjusted p is below 0.05. The halt readings are not members of the Holm family: they carry counts with Wilson 95% CIs, decided by the pre-written ordering rules.

The (a) vs (b) members are model-based approximate tests. The sign-flip rests on an assumed symmetry of the paired differences about zero under the exchangeability null, and the derangement makes adjacent paired differences dependent, since arm (b) episode s-1 replays arm (a) episode s's schedule. I assume the schedule effect is additively separable from the seed, so the schedule component cancels from the mean difference, and the dependence makes the intervals conservative rather than anti-conservative. If that assumption fails, neither the cancellation nor the conservative direction is established, and the dependence travels as a stated limitation of the approximate test. The lesion members carry the same kind of limitation: the sign-flip rests on the matched controls being exchangeable with the lesion under the null, which the matching supports but does not establish.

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

The full distribution across the eight pre-written readings, over all 20 arm (a) episodes, with Wilson 95% CIs:

| Reading | Count | Wilson 95% CI |
|---|---|---|
| No contact | 0 | [0.000, 0.161] |
| Contact, no valid baseline | 14 | [0.481, 0.855] |
| Valid baseline, no aDN fall, no body halt | 6 | [0.145, 0.519] |
| Valid baseline, aDN fall, no body halt | 0 | [0.000, 0.161] |
| Valid baseline, body halt, no aDN fall | 0 | [0.000, 0.161] |
| aDN fall precedes body halt | 0 | [0.000, 0.161] |
| aDN fall precedes body halt by more than the lag bound | 0 | [0.000, 0.161] |
| Body halt precedes or coincides with aDN fall | 0 | [0.000, 0.161] |

The halt reading could not be computed for 14 of 20 contacting episodes, which had no valid baseline.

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

Readings. Closed vs open loop: "Own-history advantage not demonstrated". Own-history advantage not demonstrated: under this decoder and body, open-loop replay of a foreign sensory history made no demonstrated difference to the walking endpoints, within the registered equivalence bounds. Closed vs no drive: "Arm (a) differs from the no-drive control", as expected. Lesion: "E-Pathway (walking, selected aDN1 + aDN2-left output set)", not set-dependent. Under this encoder, decoder and body, blocking the output weights of the selected aDN1 + aDN2-left output set changed velocity and distance beyond its matched controls, on the matched features of section 5.4; neuropil matching was not feasible and the right aDN2 identification is unresolved, and the interpretation is restricted accordingly.

The lesion members are claimed AND equivalent, the same pattern as Part 7 member 6. The lesion slows the fly by 1.74 mm/s on an intact 13.39 mm/s, a 13.0% slowing (distance 13.1%), with the 95% CI entirely below zero and entirely inside the plus or minus 25% equivalence bound. It is a real change, below the materiality band. This matches the measured premise response of section 3, a 16.4% fall in decoded command, also below the 25% band. The lesion result is a perturbation result, not a test of the selected set at that band.

## 5. The matched controls are intact

I checked the spike-table hashes in the run-set progress file. All five matched-control configurations are bit-identical to INT at all 20 seeds: the same SHA-256 at every seed, for C-aDN-1 through C-aDN-5. L-aDN differs from INT at all 20 seeds. The control sets were selected on a baseline rate of 0.0 Hz (src/closed_loop/matched_controls_7b.json): silent neurons. Blocking their output weights changes nothing in these episodes, so each control episode is the intact episode repeated.

The lesion comparison is therefore effectively lesion versus intact, not lesion versus five distinct active control lesions. The numbers above are unchanged, they follow the frozen script exactly, but the "matched control" design did not produce five independent controls. The per-set mean differences are identical across all five sets (-1.74 mm/s, -16.91 mm), because the sets are identical. This limitation travels with the lesion reading, alongside the frozen ones: neuropil matching was not feasible, and the right aDN2 identification is unresolved.

## 6. Precision

The precision projection recommends N = 20 and meets the target at 20 on both primary endpoints. The projected 95% CI half-width at N = 20 is 0.11 mm/s on velocity (target 2.01) and 1.12 mm on distance (target 19.42). No extension is needed.

The projection follows preregistration section 7: the contrast variance is 1.2 times the across-seed variance s squared (rho = 0, the conservative case), and the projected 95% CI half-width at N is 1.96 times the square root of (1.2 s squared over N). The target is 15% of the intact-condition mean. 1.96 is the normal value; the t value at 19 degrees of freedom is 2.09, so the normal approximation is slightly optimistic and the projection is a planning figure, not the analysis.

## 7. The remaining section 6 endpoints

Endpoint 3, aDN firing rates over the walking phase (chunks 4 to 99), pooled aDN1 plus aDN2-left and the two neurons separately, mean across the 20 seeds with the across-seed range alongside:

| Configuration | Pooled aDN (Hz) | aDN1 (Hz) | aDN2-left (Hz) |
|---|---|---|---|
| (a) closed loop | 40.92 (38.02 to 42.81) | 20.25 (18.85 to 21.35) | 20.67 (19.17 to 21.56) |
| (b) open-loop replay | 41.34 (38.44 to 43.23) | 20.42 (19.06 to 21.25) | 20.92 (19.38 to 21.98) |
| (c) no drive | 0.00 | 0.00 | 0.00 |
| INT | 40.86 (38.02 to 43.23) | 20.17 (18.75 to 21.15) | 20.70 (19.27 to 22.08) |
| L-aDN | 33.04 (30.94 to 35.21) | 13.44 (12.29 to 14.58) | 19.60 (18.65 to 20.63) |
| C-aDN-1 to C-aDN-5 | identical to INT at every seed | identical to INT at every seed | identical to INT at every seed |

The lesion lowers the pooled rate by 7.82 Hz against INT, a 19.1% fall. The fall sits mostly in aDN1, down 33.4% (13.44 against 20.17 Hz), while aDN2-left falls only 5.3% (19.60 against 20.70 Hz). The pooled 33.04 Hz matches the premise check, which measured 33.3 Hz lesioned against 41.1 Hz intact.

Endpoint 4, mean absolute yaw rate over the walking phase: arm (a) 0.636 rad/s (0.602 to 0.661), arm (b) 0.640 rad/s (0.599 to 0.687), INT 0.634 rad/s (0.604 to 0.661), L-aDN 0.542 rad/s (0.489 to 0.579), arm (c) 0.0006 rad/s. The rate is not near zero in any walking arm. That is a finding about the body and the command, the heading wanders about plus or minus 5 degrees chunk to chunk while the trajectory holds the line, not a claim about lateralised control, because no right-side descending set exists to support one. The lesion walks slower and yaws less, 0.542 against 0.634 rad/s.

Endpoint 5, halt latency: no halt occurred in any episode with contact, so no halt latency exists to report. The no-halt counts are arm (a) 20 of 20, arm (b) 20 of 20, INT 20 of 20, L-aDN 20 of 20, and C-aDN-1 to C-aDN-5 20 of 20 each. Arm (c) made no contact, so no halt latency applies there.

Endpoint 6, contact occurrence and onset chunk: arm (a) 20 of 20, chunks 22 to 25, median 23.5; arm (b) 20 of 20, chunks 22 to 25, median 23.5; INT 20 of 20, chunks 22 to 26, median 24.0; L-aDN 20 of 20, chunks 25 to 29, median 27.0; C-aDN-1 to C-aDN-5 the same as INT; arm (c) 0 of 20. The lesion contacts later, median chunk 27 against 24, which follows from its slower walking.

Endpoint 7, tripod coordination index over walking chunks (speed above 2 mm/s): arm (a) 0.169 (0.112 to 0.247) over 97.45 walking chunks (97 to 98); arm (b) 0.172 (0.112 to 0.216) over 97.45; INT 0.163 (0.124 to 0.214) over 97.4 (96 to 98); L-aDN 0.138 (0.093 to 0.186) over 96.95 (96 to 98); arm (c) has no walking chunks, so no index. Only about one walking chunk in six matches a clean alternating tripod at chunk resolution; the common patterns are four- and five-leg contact, so the index records the gait as executed, not the tripod the controller was reset to.

Section 5 post-switch-off monitoring: JON never switched off in any of the 20 arm (a) episodes, the JON drive stayed on throughout, so there are zero switch-off events and the check has nothing to test in this run set. For scale, the JON count in an ON chunk (chunk 10) averages 2153.6 spikes across the 20 episodes.

## 8. Scoping: what this is and is not

These statements travel with every claim in this report. The JON channel is a constructed sensory signal with arbitrary routing, not biological mechanosensation. The sugar signal gated by food contact is a constructed sensory signal, not biological gustatory transduction. The JON channel, the sugar gating join, and every walk/halt behaviour in this report are OUTSIDE THE VALIDATED ENVELOPE. Leg contact is physical contact; the join from contact transitions to JON drive is encoder, class D; the JON to aDN dynamics it gates are E1; the decoder is class D; the stepping pattern is the packaged controller's, class C, and the connectome-side claim extends only to the descending signal. Walk/halt claims from this freeze are E1 + D + C.

The lesion target is the selected aDN1 + aDN2-left output set. The right aDN2 identification is unresolved, so this does not test a complete bilateral aDN pathway, and neuropil matching was not feasible. The premise check measured a mean fall of 16.4% in decoded command, the pooled rate falling from 41.1 Hz intact to 33.3 Hz lesioned, below the 25% materiality band. The lesion is therefore a measured output-weight perturbation, not a test of the selected set at the 25% band, and no null lesion result may be read as showing the selected set plays no role in walking.

Status of the section 9 obligations that accompany the headline: the encoder sensitivity check (JON rows) is outstanding; RQ-P1 is outstanding; RQ-P2 is outstanding; RQ-P7 compute reporting is discharged by the run records; RQ-P6 (at least 1 case) is outstanding. This report is not Core-B-complete, and the headline may not be relied on for Part 8 claims until those obligations are discharged or their absence is recorded with the reason.

Run record: the frozen preregistration is tag part7b-prereg-v1, commit cd21efb, SHA-256 19d7021bfdf7e643f0b77c2dec253ad1d6248c9af27838541d1c017ec78a02d6. The frozen brain is commit e1f40462a68cfd2f87325ec0fc4e519bf667db09, tag part3-prereg-v2. The expert check was satisfied by a signed waiver on 2 Dec 2026; no expert check is on record, this document must not be described as expert-checked, and the human expert check remains owed at the Part 8 final gate. Each run manifest records the frozen brain commit and tag and this freeze commit and tag; the tracked files were clean at run time and the working tree was dirty only in untracked result directories, the run outputs themselves.

## 9. What this leaves

The walk/halt experiment ran clean: 200 of 200 valid, anchor passed, sustained walking demonstrated, precision met. Three findings stand. First, the fly walks to food and does not stop there, in the episodes the frozen rule can read. Second, own-history advantage not demonstrated: under this decoder and body, open-loop replay of a foreign sensory history made no demonstrated difference to the walking endpoints, within the registered equivalence bounds. Third, blocking the selected aDN1 + aDN2-left output set slows walking by about 13%, a real but sub-material perturbation.

Two limitations travel with those findings. The halt measurement could be read on only 6 of 20 episodes because the pre-contact aDN rate runs at 41 to 51 Hz, above the frozen 20 to 40 Hz window. And the five matched controls are bit-identical to intact, so the lesion comparison has no active control arm behind it. Both are properties of the frozen design as executed, recorded here rather than re-run or reworded.
