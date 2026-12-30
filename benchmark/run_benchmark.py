#!/usr/bin/env python3
"""Benchmark for the loop-first skills' scripts. Deterministic, no network, no LLM calls.

1. Mutation test: 10 seeded bugs in a toy long-read fusion caller, on 3 synthetic datasets.
   Which bugs does each check layer catch?
     baseline   - "it ran": exit code 0 and a non-empty fusion table
     invariants - bioinvariants.py (fusion table + read conservation)
     truth      - compare to the known spiked-in fusions
2. Fast feedback: full data vs a seeded fixture from make_fixture.py (time, same verdicts?).
3. loop_audit verdicts on three toy repos with known stage.
4. pyramid_audit on a hand-labelled CLAUDE.md (labels written before the first run).
5. Always-loaded cost of the plugin's own skill descriptions.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SK = HERE.parent / "loop-first" / "skills"
INV = SK / "verify-before-done/scripts/bioinvariants.py"
FIX = SK / "fast-feedback/scripts/make_fixture.py"
LOOP = SK / "loop-check/scripts/loop_audit.py"
PYR = SK / "push-checks-up/scripts/pyramid_audit.py"
FM = HERE / "fusion_mini"
WORK = Path(os.environ.get("BENCH_WORK", "/tmp/loopfirst_bench"))
OUT = HERE / "results"

MUTANTS = ["swap_partners", "no_self_filter", "support_off_by_one", "genome_offset", "no_dedup",
           "no_min_support", "drop_last_read", "nan_frac", "zero_based_pos", "chr_strip"]
PY = sys.executable


def run(cmd, env=None):
    return subprocess.run(cmd, capture_output=True, text=True, env=env)


def call(data: Path, prefix: Path, mutant: str) -> tuple[int, float]:
    env = dict(os.environ, FUSION_MUTANT=mutant)
    t = time.perf_counter()
    r = run([PY, str(FM / "caller.py"), str(data / "reads.tsv"), str(data / "genes.bed"),
             str(data / "genome.sizes"), str(prefix)], env)
    return r.returncode, time.perf_counter() - t


def keyset(path: Path) -> set[tuple]:
    rows = [ln.rstrip("\n").split("\t") for ln in open(path)][1:]
    return {tuple(r[:6]) for r in rows if r and r[0]}


def layers(data: Path, prefix: Path, rc: int, truth: set[tuple]) -> dict:
    fus = Path(str(prefix) + ".fusions.tsv")
    nrows = sum(1 for _ in open(fus)) - 1 if fus.exists() else 0
    baseline = rc != 0 or nrows < 1
    i1 = run([PY, str(INV), "check", "--type", "fusion", str(fus), "--genome", str(data / "genome.sizes")])
    i2 = run([PY, str(INV), "conserve", "--summary", str(prefix) + ".summary.tsv"])
    inv = i1.returncode != 0 or i2.returncode != 0
    tr = keyset(fus) != truth
    first_err = next((ln.strip() for ln in (i1.stdout + i2.stdout).splitlines() if "error:" in ln), "")
    return {"baseline": baseline, "invariants": inv, "truth": tr, "first_invariant_error": first_err}


def mutation_matrix(data: Path, tag: str) -> dict:
    truth = keyset(data / "truth.tsv")
    res = {}
    for m in [""] + MUTANTS:
        prefix = WORK / f"{tag}.{m or 'clean'}"
        rc, _ = call(data, prefix, m)
        res[m or "clean"] = layers(data, prefix, rc, truth)
    return res


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


def main() -> int:
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(exist_ok=True)
    results: dict = {}

    # 1. mutation test on three datasets
    seeds = [7, 11, 23]
    per_seed = {}
    for s in seeds:
        d = WORK / f"data_s{s}"
        run([PY, str(FM / "gen_data.py"), str(d), "--reads", "50000", "--seed", str(s)])
        per_seed[s] = mutation_matrix(d, f"s{s}")
    results["mutation"] = per_seed

    # 2. fast feedback: big data vs fixture
    big = WORK / "data_big"
    run([PY, str(FM / "gen_data.py"), str(big), "--reads", "400000", "--seed", "7"])
    _, t_full = call(big, WORK / "big.clean", "")
    fx = WORK / "data_fixture"
    fx.mkdir(exist_ok=True)
    for f in ("genes.bed", "genome.sizes", "truth.tsv"):
        (fx / f).write_bytes((big / f).read_bytes())
    args = [PY, str(FIX), "table", str(big / "reads.tsv"), str(fx / "reads.tsv"), "-n", "4000",
            "--seed", "1", "--header", "--keep-ids", str(big / "truth_read_ids.txt")]
    t = time.perf_counter()
    run(args)
    t_make = time.perf_counter() - t
    h1 = sha(fx / "reads.tsv")
    run(args)
    h2 = sha(fx / "reads.tsv")
    _, t_fix = call(fx, WORK / "fix.clean", "")
    fix_matrix = mutation_matrix(fx, "fix")
    big_matrix = mutation_matrix(big, "big")
    results["fast_feedback"] = {
        "full_reads": 400000, "fixture_reads": sum(1 for _ in open(fx / "reads.tsv")) - 1,
        "full_seconds": round(t_full, 2), "fixture_seconds": round(t_fix, 3),
        "make_fixture_seconds": round(t_make, 2),
        "speedup": round(t_full / t_fix, 1), "fixture_deterministic": h1 == h2,
        "same_verdicts_as_full": {m: fix_matrix[m] == big_matrix[m] or
                                  {k: fix_matrix[m][k] for k in ("invariants", "truth")} ==
                                  {k: big_matrix[m][k] for k in ("invariants", "truth")}
                                  for m in fix_matrix},
        "fixture_matrix": fix_matrix,
    }

    # 3. loop audit
    expected = {"bare_scripts": "low-trust", "tests_only": "low-trust", "full_loop": "factory-ready"}
    la = {}
    for repo, exp in expected.items():
        r = json.loads(run([PY, str(LOOP), str(HERE / "toy_repos" / repo), "--json"]).stdout)
        la[repo] = {"expected": exp, "got": r["stage"], "next_fixes": r["next_fixes"]}
    results["loop_audit"] = la

    # 4. pyramid audit vs labels
    labels = [ln.rstrip("\n").split("\t") for ln in open(HERE / "rules/labels.tsv") if ln.strip()]
    pa = json.loads(run([PY, str(PYR), str(HERE / "rules/CLAUDE.md"), "--json"]).stdout)
    found, agree, rows = 0, 0, []
    for prefix, lab in labels:
        hit = next((r for r in pa["rules"] if r["rule"].startswith(prefix)), None)
        got = hit["layer"] if hit else None
        found += hit is not None
        agree += got == lab
        rows.append({"rule": prefix, "label": lab, "got": got})
    results["pyramid_audit"] = {"rules": len(labels), "found": found, "layer_agrees": agree, "rows": rows,
                                "claude_md_tokens_est": pa["summary"]["claude_md_tokens_est"]}

    # 5. plugin's own description cost
    pc = json.loads(run([PY, str(PYR), str(SK.parent), "--json"]).stdout)
    results["plugin_skills"] = len(list(SK.glob("*/SKILL.md")))
    results["plugin_description_tokens_est"] = pc["summary"]["skill_description_tokens_est"]

    (OUT / "results.json").write_text(json.dumps(results, indent=2))
    write_md(results)
    print((OUT / "results.md").read_text())
    return 0


def write_md(r: dict) -> None:
    L = ["# loop-first benchmark results", ""]
    seeds = list(r["mutation"])
    L.append("## 1. Seeded bugs in a toy fusion caller (3 datasets x 50,000 reads)")
    L.append("")
    L.append("| bug | ran OK? (baseline catches) | invariants catch | truth set catches | first invariant error |")
    L.append("|---|---|---|---|---|")
    tot = {"baseline": 0, "invariants": 0, "truth": 0, "either": 0}
    for m in ["clean"] + MUTANTS:
        cells = []
        for layer in ("baseline", "invariants", "truth"):
            n = sum(r["mutation"][s][m][layer] for s in seeds)
            cells.append(f"{n}/{len(seeds)}")
            if m != "clean":
                tot[layer] += n
        if m != "clean":
            tot["either"] += sum(r["mutation"][s][m]["invariants"] or r["mutation"][s][m]["truth"] for s in seeds)
        err = r["mutation"][seeds[0]][m]["first_invariant_error"].replace("|", "/")[:70]
        L.append(f"| {m} | {cells[0]} | {cells[1]} | {cells[2]} | {err} |")
    n = len(MUTANTS) * len(seeds)
    L += ["", f"Totals over {n} bug runs: baseline {tot['baseline']}, invariants {tot['invariants']}, "
          f"truth {tot['truth']}, invariants or truth {tot['either']}. Clean runs flagged: "
          f"{sum(r['mutation'][s]['clean'][k] for s in seeds for k in ('baseline', 'invariants', 'truth'))}.", ""]
    ff = r["fast_feedback"]
    same = sum(ff["same_verdicts_as_full"].values())
    L += ["## 2. Fast feedback: fixture vs full data", "",
          f"- Full: {ff['full_reads']:,} reads, {ff['full_seconds']} s per run.",
          f"- Fixture: {ff['fixture_reads']:,} reads (truth reads forced in), {ff['fixture_seconds']} s per run, "
          f"{ff['speedup']}x faster; built in {ff['make_fixture_seconds']} s.",
          f"- Same seed gives identical fixture: {ff['fixture_deterministic']}.",
          f"- Same catch/miss verdict as the full data for {same} of {len(ff['same_verdicts_as_full'])} "
          "versions (clean + 10 bugs).", ""]
    L += ["## 3. loop_audit on toy repos", ""]
    for k, v in r["loop_audit"].items():
        L.append(f"- {k}: expected {v['expected']}, got {v['got']}")
    pa = r["pyramid_audit"]
    L += ["", "## 4. pyramid_audit on a labelled CLAUDE.md (22 rules)", "",
          f"- Rules found: {pa['found']}/{pa['rules']}; layer matches my label: {pa['layer_agrees']}/{pa['rules']}.",
          "- Misses: " + "; ".join(f"{x['rule']} (label {x['label']}, got {x['got']})"
                                   for x in pa["rows"] if x["got"] != x["label"]), "",
          "## 5. Context cost", "",
          f"- The plugin's {r['plugin_skills']} skills load about {r['plugin_description_tokens_est']} tokens of descriptions "
          "into every conversation (chars/4 estimate; manual-only skills cost nothing).", ""]
    (OUT / "results.md").write_text("\n".join(L))


if __name__ == "__main__":
    sys.exit(main())
