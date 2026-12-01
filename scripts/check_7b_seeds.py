#!/usr/bin/env python3
"""Seed registry check for the Part 7b preregistration.

Two checks, both from section 7 and section 12 item 7 of
docs/walk_halt_preregistration_DRAFT.md:

1. Pairwise disjointness: every seed block listed in the document is
   disjoint from every other registered block (this gate's blocks and
   every prior gate's blocks). No seed is used by more than one purpose.

2. Artefact scan: every seed actually used in the run artefacts under
   repo/results falls inside a listed block, and none falls inside
   8400-8499 (the permutation-test block, which holds analysis seeds
   only; no episode ever runs under them).

The block list below is transcribed from the document's section 7 table
and its "Disjoint from" list. One entry needs a note: the document lists
the discriminating-tests blocks as "7000-7219, 7180". Seed 7180 is the
discriminating-tests determinism check seed, and it lies inside the
7000-7219 range (the range covers 7000-7180 plus 7190-7219, with
7181-7189 as an unused buffer). It is a single seed inside that range,
not a separate block, so it is not listed twice here; listing it twice
would report a false overlap.

Usage: python3 scripts/check_7b_seeds.py
Exit code 0 when both checks pass, 1 otherwise.
"""

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RESULTS = REPO / "results"

# (name, first seed, last seed), inclusive. Transcribed from section 7.
BLOCKS = [
    # This gate's blocks (section 7 seed-block allocation).
    ("7b characterisation arms (a)-(c)", 8000, 8019),
    ("7b toggle probe P5", 8020, 8020),
    ("7b lesion premise check P7", 8021, 8025),
    ("7b determinism check P6", 8099, 8099),
    ("7b intervention, frozen decoder", 8100, 8119),
    ("7b intervention, refit decoder", 8120, 8139),
    ("7b intervention refit calibration counterparts", 8140, 8209),
    ("7b intervention N-extension, frozen decoder", 8210, 8219),
    ("7b matched-control selection seed", 8300, 8300),
    ("7b matched-control selection stream", 8301, 8399),
    ("7b permutation tests", 8400, 8499),
    ("7b bootstrap seed", 20261137, 20261137),
    ("7b reserved analysis seeds", 20261138, 20261140),
    # Prior gates (section 7 "Disjoint from" list).
    ("Part 3", 3000, 3089),
    ("Part 3 single seed", 9999, 9999),
    ("Part 2b", 4100, 4299),
    ("Rung", 6100, 6379),
    ("Rung single seed", 9998, 9998),
    ("Part 5/7", 5000, 5009),
    ("Part 5/7", 5100, 5120),
    ("Part 5/7", 5200, 5219),
    ("Part 5/7", 5300, 5319),
    ("Part 5/7", 5400, 5519),
    ("Part 5/7", 5699, 5699),
    ("Part 5/7", 5700, 5700),
    ("Part 5/7", 5701, 5799),
    ("Part 5/7", 5800, 5819),
    ("Part 5/7", 6000, 6099),
    ("Discriminating tests", 7000, 7219),
    ("Analysis seeds, prior gates", 20261123, 20261136),
]

PERMUTATION_BLOCK = (8400, 8499)

# Pre-registry exceptions: seeds used before any seed registry existed.
# Seed 0 was used by a Part 2 smoke run
# (results/validation/runs/part2-smoke-sugar-seed0), which predates the
# seed registry entirely. It is recorded here, not treated as an
# unregistered seed, and no new use of seed 0 is permitted.
PRE_REGISTRY_EXCEPTIONS = {0}


def overlaps(a, b):
    return a[1] <= b[2] and b[1] <= a[2]


def check_disjointness():
    """Check 1: every pair of registered blocks is disjoint."""
    problems = []
    for i, first in enumerate(BLOCKS):
        for second in BLOCKS[i + 1:]:
            if overlaps(first, second):
                problems.append(
                    f"{first[0]} ({first[1]}-{first[2]}) overlaps "
                    f"{second[0]} ({second[1]}-{second[2]})"
                )
    return problems


def block_of(seed):
    """Name of the block a seed falls inside, or None."""
    for name, lo, hi in BLOCKS:
        if lo <= seed <= hi:
            return name
    return None


def collect_used_seeds():
    """Check 2: collect every seed actually used under repo/results.

    Seeds are read from "seed" keys (and keys ending in "_seed", which
    hold analysis and selection seeds) in JSON files, and from
    directory and file names of the form seedNNNN.
    Returns (found, unreadable): found maps a seed value to the list of
    places it was seen; unreadable lists JSON files that could not be
    parsed (skipped, not treated as seeds).
    """
    found = {}
    unreadable = []
    seed_name = re.compile(r"seed(\d+)", re.IGNORECASE)

    def record(seed, where):
        found.setdefault(seed, []).append(where)

    for path in sorted(RESULTS.rglob("*")):
        m = seed_name.search(path.name)
        if m:
            record(int(m.group(1)), str(path.relative_to(REPO)))
        if path.is_file() and path.suffix == ".json":
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                unreadable.append(str(path.relative_to(REPO)))
                continue
            stack = [data]
            while stack:
                item = stack.pop()
                if isinstance(item, dict):
                    for key, value in item.items():
                        if isinstance(value, int) and not isinstance(value, bool) and (
                            key == "seed" or key.endswith("_seed")
                        ):
                            record(value, str(path.relative_to(REPO)))
                        stack.append(value)
                elif isinstance(item, list):
                    stack.extend(item)
    return found, unreadable


def main():
    problems = []

    disjoint_problems = check_disjointness()
    if disjoint_problems:
        problems.extend("disjointness: " + p for p in disjoint_problems)
        print(
            f"Check 1 (disjointness): FAIL, {len(BLOCKS)} blocks, "
            f"{len(disjoint_problems)} overlaps"
        )
    else:
        print(
            f"Check 1 (disjointness): PASS, {len(BLOCKS)} blocks, "
            "no overlaps"
        )

    found, unreadable = collect_used_seeds()
    outside = {}
    inside_permutation = []
    for seed, places in sorted(found.items()):
        if PERMUTATION_BLOCK[0] <= seed <= PERMUTATION_BLOCK[1]:
            inside_permutation.append(seed)
        if block_of(seed) is None and seed not in PRE_REGISTRY_EXCEPTIONS:
            outside[seed] = places
    if outside:
        for seed, places in sorted(outside.items()):
            problems.append(
                f"artefact scan: seed {seed} used in {len(places)} place(s) "
                f"but falls inside no listed block (first seen in {places[0]})"
            )
    if inside_permutation:
        for seed in inside_permutation:
            problems.append(
                f"artefact scan: seed {seed} falls inside 8400-8499, "
                "the permutation-test block, which no episode may use"
            )
    print(
        f"Check 2 (artefact scan): {len(found)} distinct seeds found in "
        f"{sum(len(v) for v in found.values())} places under results/, "
        f"{len(unreadable)} unreadable JSON files skipped"
    )
    if outside or inside_permutation:
        print(
            f"Check 2 (artefact scan): FAIL, "
            f"{len(outside)} seeds outside every listed block, "
            f"{len(inside_permutation)} seeds inside 8400-8499"
        )
    else:
        print(
            "Check 2 (artefact scan): PASS, every used seed falls inside "
            "a listed block and none falls inside 8400-8499"
        )

    if problems:
        print("\nProblems:")
        for problem in problems:
            print("  - " + problem)
        return 1
    print("\nAll seed checks pass.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
