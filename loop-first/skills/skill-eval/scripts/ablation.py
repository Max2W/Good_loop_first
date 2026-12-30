#!/usr/bin/env python3
"""ablation: blind the results of ab_run.sh, and apply a keep/prune rule fixed in advance.

  ablation.py blind RESULTS_DIR OUT_DIR --key key.tsv [--seed N]
  ablation.py decide scores.tsv --big full --small lean [--margin 2] [--min-runs 3]

decide compares the per-task median scores of the two arms, averages the differences, and says
KEEP only if the bigger text wins by at least the margin without failing more checks.
Exit codes: 0 decided, 3 inconclusive, 2 bad input.
"""
from __future__ import annotations

import argparse
import csv
import random
import shutil
import sys
import tarfile
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

# Anything that would tell the judge which arm it is looking at.
REVEALING = {".git", ".claude", ".cursor", "claude.md", "claude.local.md", "agents.md"}


def fail(msg: str):
    print(f"error: {msg}", file=sys.stderr)
    raise SystemExit(2)


def safe_member(member, dest):
    """Skip links and paths that point outside the sample (a virtualenv has some) instead of stopping."""
    try:
        return tarfile.data_filter(member, dest)
    except tarfile.FilterError as e:
        print(f"skipped {member.name}: {e}", file=sys.stderr)
        return None


def blind(a) -> int:
    finals = sorted(Path(a.results).glob("*.final.tgz"))
    if not finals:
        fail(f"no *.final.tgz files in {a.results}")
    out, key = Path(a.out), Path(a.key)
    if out.exists() and any(out.iterdir()):
        fail(f"{out} is not empty")
    if out.resolve() in key.resolve().parents:
        fail("keep the key outside the folder you give the judge")
    random.Random(a.seed).shuffle(finals)
    rows = []
    for n, f in enumerate(finals, 1):
        task, arm, run = f.name[: -len(".final.tgz")].rsplit(".", 2)
        dest = out / f"sample-{n:02d}"
        dest.mkdir(parents=True)
        with tarfile.open(f) as t:
            t.extractall(dest, filter=safe_member)
        for p in sorted(dest.rglob("*"), key=lambda p: len(p.parts), reverse=True):
            if p.name.lower() in REVEALING:
                shutil.rmtree(p) if p.is_dir() and not p.is_symlink() else p.unlink()
        rows.append((dest.name, task, arm, run))
    with open(key, "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(("sample", "task", "arm", "run"))
        w.writerows(rows)
    print(f"{len(rows)} samples in {out}. Don't show the judge {key}.")
    return 0


def decide(a) -> int:
    scores: dict = defaultdict(lambda: defaultdict(list))
    failed: dict = defaultdict(list)
    with open(a.scores, newline="") as fh:
        rd = csv.DictReader(fh, delimiter="\t")
        missing = {"arm", "task", "run", "score"} - set(rd.fieldnames or [])
        if missing:
            fail(f"{a.scores} lacks column(s): {', '.join(sorted(missing))}")
        for r in rd:
            try:
                scores[r["arm"]][r["task"]].append(float(r["score"]))
                failed[r["arm"]].append(int(r.get("failed_checks") or 0))
            except ValueError:
                fail(f"line {rd.line_num}: score and failed_checks must be numbers")
    for arm in (a.big, a.small):
        if arm not in scores:
            fail(f"no rows for arm '{arm}' (found: {', '.join(sorted(scores)) or 'none'})")
    big, small = scores[a.big], scores[a.small]
    if set(big) != set(small):
        fail("the two arms were not run on the same tasks")

    print(f"task\t{a.big} median (range)\t{a.small} median (range)\tdifference")
    diffs = []
    for task in sorted(big):
        b, s = big[task], small[task]
        diffs.append(median(b) - median(s))
        print(f"{task}\t{median(b):g} ({min(b):g}-{max(b):g})\t{median(s):g} ({min(s):g}-{max(s):g})\t{diffs[-1]:+g}")
    diff = mean(diffs)
    fb, fs = mean(failed[a.big]), mean(failed[a.small])
    print(f"\nMean difference {diff:+.2f}, margin {a.margin:g}. Failed checks per run: {a.big} {fb:.2f}, {a.small} {fs:.2f}.")

    fewest = min(len(v) for arm in (big, small) for v in arm.values())
    if fewest < a.min_runs:
        print(f"INCONCLUSIVE: only {fewest} run(s) in at least one cell, need {a.min_runs}.")
        return 3
    if diff >= a.margin and fb <= fs:
        print(f"KEEP {a.big}: it earns its extra text.")
    elif fs > fb:
        print(f"INCONCLUSIVE: {a.small} fails more checks. Find out which text prevents that before pruning.")
        return 3
    else:
        print(f"PRUNE to {a.small}: the extra text did not pay for itself.")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("blind")
    b.add_argument("results")
    b.add_argument("out")
    b.add_argument("--key", required=True)
    b.add_argument("--seed", type=int, default=None)
    b.set_defaults(fn=blind)
    d = sub.add_parser("decide")
    d.add_argument("scores")
    d.add_argument("--big", required=True)
    d.add_argument("--small", required=True)
    d.add_argument("--margin", type=float, default=2.0)
    d.add_argument("--min-runs", type=int, default=3)
    d.set_defaults(fn=decide)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
