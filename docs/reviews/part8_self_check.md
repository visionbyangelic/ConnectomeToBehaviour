# Part 8 self-check: claims against evidence

Date: 8 Dec 2026. I did this check myself, by research, at my own instruction. It is my own verification against the files, the code and the records. It is not a human expert check, and no human expert check is on record for Part 8. The human check remains unobtained.

## The three questions

### 1. Do the headline claims match the permitted wording and the ledger evidence?

Part 7 (docs/part7_analysis.md, commit 4281665c, SHA-256 da3a85b9):

- Closed-loop peak E: member 1, (a) vs (c), plus 2.0426 [2.0322, 2.0513], Holm 0.0009, claimed. The machine record (src/closed_loop/part7_analysis_values.json, steps/family_part5/ac_peak) gives the same values. The headline 2.043 [2.032, 2.051] is the rounded form. Matches.
- Suppression ratio: the report states 0.121 [0.116, 0.127] (member 5, sections 3 and 15). The machine record gives mean 0.121208, CI [0.115723, 0.127332]. The characterisation report states the same 0.121 [0.116, 0.127]. Note: the figure 0.126 [0.115, 0.138] that sometimes appears as a Part 7 headline is the Part 3 taste rung headline (docs/taste_conditions_results.md, bitter at 200 Hz, sugar right-only), a different experiment. It is not a Part 7 number. The Part 7 report is correct as written.
- Nine-member Holm family: members 1, 2, 4, 5, 7, 8 and 9 at Holm 0.0009, claimed; member 6 at 0.0016, claimed; member 3 at 0.1454, not claimed, TOST equivalent. The machine record confirms every value. Member 6 is claimed AND equivalent (90% CI [0.0908, 0.1454] inside plus or minus 0.5110750). The dual reading is flagged in section 7(c) and settled in the gate record: both readings can hold.
- Refit erasure: section 4.2, refit peak E difference plus 0.0058 [-0.0073, 0.0181] and mean E plus 0.0480 [-0.0787, 0.1550], both CIs include zero. I recomputed the refit means from the machine record endpoint tables (L-MN9 peak 2.0468, pooled C-MN9 2.0410; L-MN9 mean 1.7934, pooled C-MN9 1.7453) and the differences match. The frozen separations are gone under refit. Matches.
- L-GRN claimed: members 8 and 9, Holm 0.0009, claimed. The machine record confirms (member 8 diff minus 1.6133 [-1.6287, -1.5982]; member 9 diff minus 0.9578 [-0.9992, -0.9135]). Matches.
- Conclusions (section 15) against the permitted table (preregistration section 11): the loop wording, the suppression wording, the MN9 E-Pathway wording and the refit-erases wording all match the permitted rows. The GRN reading is deliberately restricted (the lesion took effect, no pathway claim), which is inside the bounds. No claim exceeds the table.

Part 7b (docs/part7b_analysis.md, commit d59ef05, SHA-256 2056283a; frozen preregistration tag part7b-prereg-v1, commit cd21efb, SHA-256 19d7021b):

- Anchor: 13.50 mm/s, inside the 9.5 to 15.9 mm/s band, 5 of 5 walking, passed. The anchor record (results/closed_loop/part7b/anchor_record.json) gives mean 13.5022, 95% CI [12.9876, 14.0168] (Student-t, df 4, descriptive). The report states the mean and the band; the CI lives in the anchor record. Verified.
- Arm means: (a) 13.41, (b) 13.48, (c) 0.004, INT 13.39, L-aDN 11.65. The machine record (results/closed_loop/part7b/analysis_7b_report.json) gives 13.409, 13.478, 0.0038, 13.395 and 11.654. Matches.
- Six-member Holm family: 0.0006 four times, 0.64 twice. The machine record gives 0.00059994 four times and 0.639536 twice. The family members match the frozen preregistration section 7 exactly. Matches.
- Halt: 0 of 6 readable episodes halt, 14 unreadable at 41 to 51 Hz. The machine record confirms: 6 valid baselines (34, 36, 38, 40, 40, 40 Hz), all with fall_chunk and halt_chunk null; 14 invalid (41 to 51 Hz); contact chunks 22 to 25; precedes count 0. The eight readings and their Wilson CIs match the machine record. Matches.
- Lesion slowing: 13.0% by velocity, 13.1% by distance, against the 25% band. I recomputed from the machine record (1.7405 / 13.3946 = 13.0%; 16.911 / 129.306 = 13.1%). Matches. The report states it as a perturbation result, not a test at the band, which matches the frozen section 8.4 and 10 wording.
- Matched controls bit-identical to INT: the machine record confirms 20 of 20 seeds identical for all five sets, and the per-set mean differences identical (minus 1.74 mm/s, minus 16.91 mm). Matches.
- Section 7 endpoints: I recomputed them independently from the episode data with the frozen endpoints() function. Pooled aDN (a) 40.92, INT 40.86, L-aDN 33.04; aDN1 (a) 20.25, INT 20.17, L-aDN 13.44; aDN2-left (a) 20.67, INT 20.70, L-aDN 19.60; yaw (a) 0.636, INT 0.634, L-aDN 0.542 rad/s; contact medians (a) 23.5, INT 24.0, L-aDN 27.0; tripod (a) 0.169, INT 0.163, L-aDN 0.138; no-halt 20 of 20 in every contacting arm. All match the report. The 19.1% pooled aDN fall, the 33.4% aDN1 fall and the 5.3% aDN2-left fall recompute exactly.
- Section 8 scoping and provenance: the standing statements, the section 9 obligation statuses, and the run record (freeze tag and commit, part3-prereg-v2, the 2 Dec 2026 waiver, tracked files clean) are all present. The waiver sentence reads "must not be described as expert-checked", matching the frozen section 12 item 1.
- Section 4 readings against the frozen section 10 permitted wording: "Own-history advantage not demonstrated", "Arm (a) differs from the no-drive control", and the E-Pathway lesion reading with the restricted-interpretation sentence all match the permitted rows exactly.

### 2. Is the assumption list complete?

Part 7: section 9 scope, section 7(a) to (g), Disclosures 1 to 10, and section 15. The list covers decoder dependence, the control fallback and its tolerances, the constructed sensory signal, the absent section 8.6 checks (no GPU), the absent RQ-P6 case, the bootstrap seed reuse, the M3 discrepancy, the section 8.2 prediction failure, the member 6 dual reading, the per-set reversals, control heterogeneity, the mean E definition and the refit secondary status. Part 7b: section 8, section 1 (model-based approximate test assumptions: sign symmetry, additive separability of the schedule effect, lesion exchangeability), section 5 (control bit-identity) and section 9. The list covers the constructed JON and sugar signals, the validated-envelope boundary, the unresolved right aDN2, the infeasible neuropil matching, the 16.4% premise, the outstanding section 9 obligations and the halt baseline limitation. I found no material assumption used in either report's conclusions that is missing from its list. One release-level item: the RQ-C5 open label is not in either report, but the reports contain no figures, and the label decision is mine and pending; the release must carry "RQ-C5 open" on every public MN9 figure.

### 3. Would I accept the reproduction and the intervention result as reported?

Reproduction: I ran the repo copy of the Part 7 analysis script myself (src/closed_loop/part7_analysis.py, SHA-256 7bde96fd, brain environment). It regenerated work/part7_analysis_values.json with SHA-256 170b571e, byte-identical to the reference copy in the repo (cmp passed). The reproduction doc (docs/reproduction.md) describes the one-command path accurately, including its limits (absolute paths, hardcoded bounds needing a hashed change, Disclosure 10 seed reuse, Part 7b not covered). I accept the reproduction.

Intervention result: Part 7, the MN9 separation is decoder-dependent (frozen claimed, refit erased) and control-driven, and the GRN lesion took effect; Part 7b, the lesion slows walking by about 13%, below the 25% band, as a measured perturbation. Both are reported with their limitations attached and the numbers check against the machine records. I accept the intervention results as reported, with those limitations.

## Discrepancies

1. The figure 0.126 [0.115, 0.138] is sometimes given as a Part 7 suppression headline. It is the Part 3 taste rung headline, not Part 7. Part 7's suppression ratio is 0.121 [0.116, 0.127], confirmed by the machine record and the characterisation report. The Part 7 report is correct; no change is needed to it. The record should carry 0.121 for Part 7.
2. The anchor 95% CI [12.99, 14.02] is not printed in the Part 7b report section 2; it lives in anchor_record.json. The report states the mean and the band and claims no CI, so this is not an error. No change is needed.
3. Neither report mentions RQ-C5. The release must carry the "RQ-C5 open" label on every public MN9 figure; the relabel decision is mine and pending. No change is needed to the reports, which contain no figures.

## Verdict

PASS. I accept the Part 7 and Part 7b reports as written, with their limitations. This check was my own verification by research. It is not a human expert check. The human expert check remains unobtained for Part 8.
