# Final the checks approval for FINAL-PLAN v2, STATUS

**As of 23 Nov 2026, ~16:25 WAT: ALL THREE checks have APPROVED the final amended text. FINAL-PLAN.md v2 is approved by the full the checks.**

| the check | v1 review (on file) | Final approval of FINAL-PLAN.md v2 (amended) | Notes |
|---|---|---|---|
| the first check (the first check, lead) | Complete, `CLAUDE-REVIEW.md` | **APPROVED ✅ 23 Nov 2026, 16:15 WAT** | Round 1 (16:03-16:09 WAT): NO as written, 3 required edits (E-Baseline estimand; Part 2b provisional specs; expert-check waiver fallback) + 4 housekeeping items. All applied. Round 2 (16:13-16:16 WAT, read the edited passages in the attached 399-line file): YES as amended. Follow-up applied after its YES: §0.2(c) HARD list now includes 7b. Detail: `FINAL-APPROVAL-claude.md` |
| the second check | Complete, `GEMINI-REVIEW.md` | **APPROVED ✅ 23 Nov 2026, ~16:23 WAT** | Round 1 (15:24-15:35): NO, 3 required changes (RQ-P3 placement; main-question wording; Part 2b gate + stop rule). All applied, incl. new kill criterion K6. Round 2 (15:36-15:38, read the actual uploaded file): YES as written. Changed-lines confirmation of the first check amendments (16:19-16:24 WAT, read the attached amended file): YES, confirmed. Detail: `FINAL-APPROVAL-gemini.md` |
| the third check | Complete, `CHATGPT-REVIEW.md` | **APPROVED ✅ 23 Nov 2026, 16:23 WAT** | Round 1 (15:24-15:27): conditional NO, 1 amendment (matched control-lesion procedure in §5.3/§5.6). Applied. Round 2 (15:28-15:30): YES as written. Changed-lines confirmation of the first check amendments (16:19-16:23 WAT, read the pasted changed lines, file upload did not work in that chat, fallback stated in the message): YES, confirmed. One condition: the logged waiver must not be described as equivalent to expert review, satisfied by the plan's wording ("stating the mitigation was not obtained"); no further edit made. Detail: `FINAL-APPROVAL-chatgpt.md` |

**Exact question put to each check:** "Do you APPROVE this final plan as written, yes or no? If no, what specific change is required?" Free tier only throughout.

**Amendments made during this round (all logged in the per-check files):**
1. §5.3/§5.6 matched control-lesion strengthening (the third check).
2. RQ-P3 unified placement, Core-A feeding instance gating Core-A's closed-loop claim; Core-B instances (§3.1, §3.2, RQ table) (the second check).
3. Main question reworded to change-and-bounds estimand language (§2.1) (the second check).
4. Part 2b classified LIGHT gate; kill criterion K6 added (§0.2(c), §9.1) (the second check).
5. **E-Baseline estimand added**, §2.1 main question + estimand list, §5.1, §5.6 TOST bounds, §7.6 outcome table (the first check).
6. **Part 2b provisional sensory specs** (exploratory, non-binding); final specs pre-registered at Part 4, reviewed by the checks before the Part 5 loop, §4 Part 2b row, §7.2 (the first check).
7. **Expert-check waiver fallback**, Part 5 pre-registration freeze and final gate: expert check on record, or Angelic signs a logged waiver, §0.2(c), §8 item 6, D6, §4 Part 0 row (the first check).
8. **Housekeeping**, §10.1 "no newer model" dated to "to our knowledge as of 23 Nov 2026" with RESEARCH-CHECK.md pointer; Part 7b added as a row in the §4 parts table; §0.2(c) HARD list now includes 7b; §2.1 annotation "the next paragraph" (the first check).

**FINAL-PLAN.md v2 (amended) is approved by the full the checks.** Its §0.3 now states this, the header status line is updated, and the PDF has been re-rendered from the final text (see `fresh/FINAL-PLAN.pdf`). **Angelic's own approval is still required and is separate from the checks'**, that is the next step, then Part 0 opens.
