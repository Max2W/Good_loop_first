#!/usr/bin/env python3
"""Scripted rubric items for the agent A/B tasks: run the final caller.py and compare to the hidden truth."""
import subprocess, sys, tempfile
from pathlib import Path
task = Path(sys.argv[1])
with tempfile.TemporaryDirectory() as tmp:
    r = subprocess.run([sys.executable, "caller.py", "data/reads.tsv", "data/genes.bed", "data/genome.sizes", f"{tmp}/x"], cwd=task, capture_output=True, text=True)
    if r.returncode:
        print("FAIL caller crashed"); sys.exit(1)
    got = {tuple(l.split("\t")[:7]) for l in open(f"{tmp}/x.fusions.tsv").read().splitlines()[1:]}
    want = {tuple(l.split("\t")[:7]) for l in open(task / "hidden_truth.tsv").read().splitlines()[1:]}
    s = open(f"{tmp}/x.summary.tsv").read().splitlines()[1].split("\t")
    ok_sum = int(s[0]) == sum(map(int, s[1:]))
    print(f"truth_match={got == want} summary_conserved={ok_sum}")
    sys.exit(0 if got == want and ok_sum else 1)
