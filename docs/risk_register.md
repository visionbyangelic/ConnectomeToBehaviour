# Risk register

I keep this register so the risks in this project are named in one place, with what I have done about each and what is still open. Likelihood and impact are my own judgement, low / medium / high. Nothing here is a claim about a living fly; every risk is about the simulation, the record or the release.

## R1. No GPU and no affordable compute, so the section 8.6 checks stay skipped

Likelihood: certain, it is already the case. Impact: high. The encoder sensitivity grid, RQ-P1 and RQ-P2 were skipped by my decision on 30 Nov 2026 because I have no GPU and cannot afford the compute even on cloud (11 to 24 days). The headline stays not Core-A-complete, and the Part 7 and Part 7b conclusions say so. What is done: the skip is decided and recorded, and the conclusions carry the limitation. What remains: nothing I can do without compute I do not have. Any reader who wants Core-A completeness must fund the compute.

## R2. The Part 7b matched controls are bit-identical to INT

Likelihood: certain, it is already the case. Impact: medium. All five matched-control configurations are bit-identical to INT at all 20 seeds, because they were selected on a baseline rate of 0.0 Hz (silent neurons), so blocking their output weights changes nothing. The lesion comparison is effectively lesion versus intact, not lesion versus five distinct active controls. What is done: the limitation is recorded in the Part 7b report (section 5) and travels with the lesion reading. What remains: a future freeze would need controls selected on active neurons; that is follow-on work, not a fix to this report.

## R3. Fourteen of twenty halt episodes cannot be read

Likelihood: certain, it is already the case. Impact: medium. In Part 7b, 14 of 20 contacting episodes had pre-contact pooled aDN rates of 41 to 51 Hz, above the frozen 20 to 40 Hz valid-baseline window, so the frozen halt rule cannot read them. Only 6 episodes are readable, and all 6 show no aDN fall and no body halt. What is done: all eight halt readings are listed with counts and intervals in the report, and the majority-unreadable wording is stated exactly. What remains: the halt question is limited by the baseline window; a future freeze would need to widen the window or change the baseline rule, by formal change before any new run.

## R4. The frozen code's hardcoded equivalence bounds need a hashed change before reuse

Likelihood: certain if the code is reused without the change. Impact: medium. The frozen analysis code hardcodes the equivalence bounds (peak 0.44, mean 0.22, contact 1.2 s). Reusing it for a new freeze without updating them would silently apply Part 7's bounds to new data. What is done: the requirement is recorded in the Part 7 report section 7(b) and in docs/reproduction.md. What remains: the hashed change itself, at the next freeze, before any new run.

## R5. No container or lockfiles in the fresh repo, and the environments live outside it

Likelihood: certain, it is already the case. Impact: medium. There is no container file and no lockfiles inside the fresh repo (the only requirements and environment files are in the preserved old build), and the brain and body environments live outside the repo. A reader on another machine rebuilds from the install commands and the full package lists in docs/environments.md. What is done: the package lists are recorded, the environments are pinned and kept separate, and docs/reproduction.md gives the one-command analysis path with its hash check. What remains: my decision at Part 8, accept the written spec or add a container and lockfiles to the repo.

## R6. The animal-data comparison (RQ-P6) is absent

Likelihood: certain, it is already the case. Impact: medium. No animal-data case exists, skipped by my decision on 30 Nov 2026. No biological claim can be made at all from this work, and the release must keep that discipline. What is done: the skip is decided and recorded, and the conclusions are model-scoped throughout. What remains: an animal-data case is follow-on work, not part of this release.

## R7. The human expert check is still owed at Part 8

Likelihood: certain until it is obtained or waived. Impact: high. Every earlier waiver is scoped to its own freeze and states plainly that the human check remains owed at Part 8. Neither a check nor a new waiver is on record for Part 8. What is done: the mail is drafted (docs/expert_check_mail.md), and the sourcing is mine alone. What remains: my decision, obtain the check or sign a logged waiver scoped to Part 8. Nobody is contacted on my behalf.

## R8. The Part 7 matched controls failed their matching tolerances under the fallback

Likelihood: certain, it is already the case. Impact: medium. Four of five MN9 control sets fail out-degree, and all GRN sets fail all four checks. The Part 7 conclusions already restrict the reading accordingly. What is done: the imbalance is recorded in the matched-controls artefact and in the report, and the lesion reading carries the restriction. What remains: a future freeze would need tighter control selection; that is follow-on work.

## R9. RQ-P1 and RQ-P2 sensitivity are absent

Likelihood: certain, it is already the case. Impact: high. Same cause as R1: no GPU and no affordable compute. The headline is not Core-A-complete. What is done: the skip is decided and recorded. What remains: compute I do not have.

## R10. The null-network families and the rule baselines were never built

Likelihood: certain, it is already the case. Impact: medium. The total and baseline estimands are not estimated, so no total fraction-of-behaviour claim and no baseline claim may be made. The release must stay pathway-only unless I decide otherwise. What is done: the scope decision is registered in the frozen preregistration, and the conclusions never state a total fraction. What remains: my release-scope decision at Part 8 (pathway-only versus total), and the null families themselves as follow-on work.

## R11. The RQ-C5 label is still open

Likelihood: certain until I decide it. Impact: low. The matched-count test ran and found the asymmetry persists under the tested matched-count configurations, but the relabel wording itself is undecided. What is done: the label stays "RQ-C5 open" and every public MN9 figure carries it. What remains: my decision on the relabel wording.

## R12. The M3 discrepancy and the section 8.2 prediction failure stand

Likelihood: certain, they are already recorded. Impact: low. M3 stands outside its band, and the MN9 refit was not rejected (measured r_hi 168.30 Hz). Both are recorded in the report and the conclusions, unadjusted. What is done: both are stated plainly wherever the headline is stated. What remains: nothing; they are findings, not errors to fix.

## R13. The reproduction path depends on this machine's paths

Likelihood: certain, it is already the case. Impact: low. The Part 7 analysis script carries absolute paths for its work and repo directories, so the one-command reproduction in docs/reproduction.md runs on this machine. What is done: the script and the values file now live in the repo under src/closed_loop/, and the hash check settles whether a reproduction worked. What remains: a reader on another machine places the repo and result directories at the same paths, or edits the two path lines; either way the hash check is the arbiter.
