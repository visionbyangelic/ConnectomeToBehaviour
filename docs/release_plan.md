# Release plan

This note states exactly what the release tag would point at and what it would contain. The tag itself is NOT created here; creating it is my decision at Part 8, after the gate closes. Nothing in this note creates a tag, a DOI or a publication.

## What the release tag would point at

The commit that closes Part 8. That commit does not exist yet. It will be the commit that records the Part 8 gate decision in the gate record and the build log, on top of all the Part 8 preparation work (the registry, the risk register, the reproduction doc, the release artefacts in src/closed_loop/, and the cleanup sample decision).

The tag name is not decided here. The frozen tags so far are part3-prereg-v2, part3-rung2-v1, v0-prototype-final, part5-prereg-v1, part6-tests-v1 and part7b-prereg-v1. The release tag follows the same naming discipline and is created only after my approval, never before.

## What the release would contain

The repo at the tagged commit, which holds:

- The plan (PLAN.md) and the foundations note (docs/project_foundations.md).
- The frozen preregistrations: Part 3 brain validation (tag part3-prereg-v2), Part 3 taste rung (tag part3-rung2-v1), Part 5 closed loop (tag part5-prereg-v1), Part 6 discriminating tests (tag part6-tests-v1), Part 7b walk/halt (tag part7b-prereg-v1).
- The checked reports: Part 7 analysis (docs/part7_analysis.md, SHA-256 da3a85b9...72ffa), Part 7b analysis (docs/part7b_analysis.md, commit d59ef05), the characterisation results, the taste results, the discriminating-tests results, the fresh-vs-old comparison, and the brain validation results. Their text is not edited after their checks; their hashes are cited in the gate records.
- The experiment registry (registry/registry.jsonl), tying every preregistration to its manifests, results and conclusions.
- The risk register (docs/risk_register.md).
- The reproduction doc (docs/reproduction.md) and the release artefacts in src/closed_loop/ (the Part 7 analysis script and its values file).
- The code (src/), the tests, the environments record (docs/environments.md), the data record (docs/connectome_data.md) and the licences (docs/licences.md).
- The gate record (docs/reviews/gate_reviews.md), the build log (track.md) and the decision log (docs/decisions_log.md), after the docs cleanup pass described below.

What the release does NOT contain: the episode result directories (results/closed_loop/part7/, part7b/, characterisation/ and the rest) are untracked in the repo. The registry records their manifest counts and paths, and the manifests themselves record code version, data hashes, seeds and settings. Publishing the episode data is a separate step, decided with the release scope.

## The Zenodo DOI step

A Zenodo DOI needs my own Zenodo account, so it cannot be done by anyone else. The steps, for me to do:

1. Create or sign in to a Zenodo account in my own name.
2. Link the GitHub repository to Zenodo (Zenodo's GitHub integration), or upload a release archive by hand.
3. Create the release on GitHub from the release tag, which triggers Zenodo to mint the DOI, or deposit the archive directly and take the DOI Zenodo issues.
4. Record the DOI in the gate record and in the registry.

No DOI exists yet. No Zenodo account step has been taken.

## Licence and attribution, which must travel with the release

Every release artefact must carry the FlyWire attribution and cite the two papers, per docs/licences.md (MIT licence text and CC BY-NC 4.0 terms verbatim). The Eon citation must be fair: cited as a design input, never attacked, per the plan section 10.2.

## What must happen before the release

- The Part 8 gate decision (the expert check or a new waiver, my call).
- The release-scope decision (pathway-only versus total), my call. The release as prepared here is pathway-only: no total fraction and no baseline claim, because the null families and the rule baselines were never built.
- The docs cleanup: I go through every doc line by line and rewrite the naming in my own voice, with a sample approved by me before the full pass (docs/cleanup_sample.md holds the sample). The checked reports' results text is not edited.
- The provenance ledger decision: whether the distributed records (manifests, hashes, values file, gate record, build log, decision log) count as the ledger, or a single ledger document is written. My call.
- The RQ-C5 label stays "RQ-C5 open" on every public MN9 figure until I decide the relabel wording.

## What the release claims

Pathway-only, as prepared: the loop sustains contact; the taste suppression ratio is 0.126; the closed-loop peak E is 2.043; the L-MN9 separation is decoder-dependent and erased on refit; the fly does not halt at food in the readable episodes; the lesion slows the fly by about 13 percent against a 25 percent bar. The headline is not Core-A-complete. No total fraction of behaviour is claimed, and no biological claim is made.
