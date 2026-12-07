# Docs cleanup sample

A sample of the project-end cleanup, for my approval before any full pass. Only this file is rewritten here; no other file is touched, and no checked report text is edited.

## The proposed replacement scheme

- "Reviewer 1", "Reviewer 2", "Reviewer 3" become "the first check", "the second check", "the third check". The three checks are the three standing checks, in the order they first ran for the part; each entry keeps its date and the document it checked, so the record stays unambiguous without any name.
- "Panel" becomes "the checks" or "the three checks".
- "Amendment Pass N" becomes "revision N".
- The verdict words stay: PASS and REQUIRE CHANGES are decisions, not names.
- Tool and account details go: no assistant or tool names, no "browser task", no "Free plan", no environment numbers. Chat URLs stay only as citations in a key at the top of the gate record, not inside the sentences.
- Who said what, when, and what was decided must survive, in my voice, in first person. Nothing is removed.

## Before and after

### 1. Part 7 gate closure, 30 Nov 2026

Before: "The conclusions were checked and passed by Reviewer 2 and Reviewer 3, Reviewer 3 on 29 Nov and Reviewer 2 with a fresh PASS at 00:05 after his first verdict was found grounded in the wrong text and corrected."

After: "The conclusions were checked and passed by the second and third checks, the third on 29 Nov and the second with a fresh PASS at 00:05 after its first verdict was found grounded in the wrong text and corrected."

### 2. The open first check, 30 Nov 2026

Before: "Reviewer 1's re-review continues in the background and joins later as a check; its request went in at 00:52 and his reply is paused at the free limit until 05:50."

After: "The first check continues in the background and joins later as a check; its request went in at 00:52 and its reply is paused until 05:50."

### 3. The first check returns PASS, 30 Nov 2026

Before: "Reviewer 1 re-review of the Part 7 report: PASS, as a check (30 Nov 2026, about 19:45 WAT). I collected his re-review in a new chat, per my rule; the old chat was not opened. The browser ran 19:31 to 19:45 WAT, Environment 1, Free plan, no upgrade. He fetched the report himself at commit 4281665c and confirmed 327 lines and SHA-256 da3a85b9."

After: "First check of the Part 7 report: PASS, as a check (30 Nov 2026, about 19:45 WAT). I collected it in a new chat, per my rule; the old chat was not opened. It fetched the report at commit 4281665c and confirmed 327 lines and SHA-256 da3a85b9."

### 4. A re-review header, 29 Nov 2026

Before: "Reviewer 2 re-review of Amendment Pass 4: PASS (29 Nov 2026, about 06:09 WAT)."

After: "Second check of revision 4: PASS (29 Nov 2026, about 06:09 WAT)."

### 5. The Part 7b gate verdicts, 6 Dec 2026

Before: "Reviewer 3 returned REQUIRE CHANGES, but I checked the numbers it cites and they are not in the analysis report: it cites INT 3.25 mm/s and LES 2.82 mm/s with labels LES and CTL, while the report says INT 13.39 mm/s and L-aDN 11.65 mm/s."

After: "The third check returned REQUIRE CHANGES, but I checked the numbers it cites and they are not in the analysis report: it cites INT 3.25 mm/s and LES 2.82 mm/s with labels LES and CTL, while the report says INT 13.39 mm/s and L-aDN 11.65 mm/s."

### 6. The gate review starting, 6 Dec 2026

Before: "The gate review started 6 Dec. Reviewer 2 returned REQUIRE CHANGES, six items, grounded in the frozen preregistration and the report."

After: "The gate review started 6 Dec. The second check returned REQUIRE CHANGES, six items, grounded in the frozen preregistration and the report."

## What this sample does not decide

- Whether "the first check", "the second check", "the third check" is the right replacement, or whether the checks should be named by what they did (for example "the check that recomputed the nine members"). That is my call.
- Where the key lives (a short key at the top of the gate record, mapping each check to the dates and documents it covered).
- The full pass itself: 29 files carry the naming, the gate record alone carries 373 mentions. The full pass happens only after I approve this sample, and only before the release, never before the gate.
