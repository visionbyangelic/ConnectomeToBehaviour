# Reproduction

How to reproduce the Part 7 headline numbers from the repo, in one command.

## The one command

From the repo root, with the brain environment:

```
~/workspace/connectome-work/envs/brain/bin/python src/closed_loop/part7_analysis.py
```

It prints each step as it goes and ends with DONE. It takes about 35 seconds.

## What it reads

- The episode logs and manifests under `results/closed_loop/part7/` (frozen and refit) and `results/closed_loop/characterisation/` (arms a to e). These live in the worktree; they are not committed, because the result directories are untracked.
- `src/closed_loop/analysis.py` (the bootstrap and permutation helpers).
- `src/closed_loop/matched_controls.json` (the matched-control sets).
- `work/verify_refit_results.json` (the refit verification record the script checks its gaps against). This file stays in scratch; the script reads it by its absolute path.

## What it writes

`work/part7_analysis_values.json`, the machine-readable record of the Part 7 analysis: per-episode endpoints for all 480 episodes (260 frozen, 220 refit), the nine-member Holm family, the TOST checks, the frozen-vs-refit gaps and the materiality bands.

## The check

The regenerated file must match the reference copy in the repo byte-identically:

```
sha256sum work/part7_analysis_values.json src/closed_loop/part7_analysis_values.json
```

Both must read:

```
170b571e8be136233a9b1d95b7f16f29832c7a783a6a476b64393484c7c47a87
```

That hash is the value recorded in the gate record and in `registry/registry.jsonl`. If the two hashes differ, the reproduction has failed and nothing downstream may be trusted until the difference is understood.

## Versions

- Python: the brain environment, `~/workspace/connectome-work/envs/brain/bin/python`.
- NumPy 1.26.4. The values file records the NumPy version it was run under; a different NumPy version may change bootstrap draws, so the hash check above is the arbiter, not the version number alone.
- The script's own SHA-256 is `7bde96fda34fe1b4fa431aded3cfc9e9a59995fb1d22e1aec15ba3382bc9c9da`, recorded in the gate record and the registry.

## Limits, stated plainly

- The script carries absolute paths (`WORK` and `REPO` point at this machine's directories), so this one-command path reproduces on this machine. A reader on another machine rebuilds by placing the repo and the result directories at the same paths, or by editing those two lines; either way the hash check above is what settles whether the reproduction worked.
- The script's hardcoded equivalence bounds (peak 0.44, mean 0.22, contact 1.2 s) need a hashed change before the code is reused for a new freeze. That change is recorded in the Part 7 report section 7(b) and in `docs/risk_register.md`; it is not made here.
- The bootstrap seed 20261128 is reused as an analysis seed (Disclosure 10 in the Part 7 report). The reuse is disclosed, not hidden: the script's own header states it, and the gate record accepts it as a disclosed exception with no rerun.
- This reproduces the Part 7 analysis values. It does not re-run any episode, and it does not reproduce the Part 7b analysis (whose script is `src/closed_loop/analysis_7b.py` and whose record is `results/closed_loop/part7b/analysis_7b_report.json`).
