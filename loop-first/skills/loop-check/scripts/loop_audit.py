#!/usr/bin/env python3
"""loop_audit: is this repo's agent loop trustworthy enough to automate?

Inspects a repository for the things that let an agent check its own work, and places it
on the ladder from the "don't automate a bad loop" whiteboard:

  low-trust   agent writes -> human verifies -> issues found     (fix the loop first)
  high-trust  agent writes -> agent verifies -> issues found     (agent can self-check)
  factory-ready  high-trust + a fast fixture + CI + a trigger    (automation is safe)

Usage: loop_audit.py [REPO] [--json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__", ".snakemake", "work", ".nextflow"}


def walk(root: Path, limit=20000):
    n = 0
    stack = [root]
    while stack:
        d = stack.pop()
        try:
            entries = list(d.iterdir())
        except OSError:
            continue
        for e in entries:
            if e.name in SKIP:
                continue
            if e.is_dir():
                stack.append(e)
            else:
                n += 1
                if n > limit:
                    return
                yield e


def read(p: Path) -> str:
    try:
        return p.read_text(errors="replace")
    except OSError:
        return ""


def audit(root: Path) -> dict:
    files = list(walk(root))
    rel = [f.relative_to(root).as_posix() for f in files]

    def has(pattern: str) -> list[str]:
        rx = re.compile(pattern)
        return [r for r in rel if rx.search(r)]

    tests = has(r"(^|/)(tests?/.*\.(py|R|sh)|test_[^/]*\.py|[^/]*_test\.py|testthat/)")
    ci = has(r"^(\.github/workflows/.*\.ya?ml|\.gitlab-ci\.yml|\.circleci/|Jenkinsfile|\.travis\.yml)")
    pyproject = read(root / "pyproject.toml")
    lint = has(r"(^|/)(\.pre-commit-config\.yaml|ruff\.toml|\.ruff\.toml|\.flake8|\.lintr|setup\.cfg)$")
    if re.search(r"\[tool\.(ruff|black|flake8|pylint)", pyproject):
        lint.append("pyproject.toml")
    types = [x for x in has(r"(^|/)(mypy\.ini|pyrightconfig\.json)$")]
    if re.search(r"\[tool\.(mypy|pyright)", pyproject):
        types.append("pyproject.toml")
    small = []
    for f, r in zip(files, rel):
        if re.search(r"(^|/)(tests?/(data|fixtures?)|test_data|fixtures?|toy|example|mini)[^/]*/", r):
            try:
                if f.stat().st_size < 5_000_000:
                    small.append(r)
            except OSError:
                pass
    workflows = has(r"(^|/)(Snakefile|[^/]*\.smk|[^/]*\.nf|nextflow\.config|Makefile|justfile|[^/]*\.wdl|[^/]*\.cwl)$")
    make_text = "\n".join(read(root / r) for r in workflows if r.endswith(("Makefile", "justfile")))
    quick = bool(re.search(r"^(quick|test|check|smoke)\s*:", make_text, re.MULTILINE))
    invariants = has(r"(bioinvariants|validate|check_outputs?|invariants?)[^/]*\.(py|sh|R)$")
    triggers = has(r"^\.github/workflows/") and [r for r in ci if re.search(
        r"schedule|cron|issues|repository_dispatch", read(root / r))]
    agent_docs = [r for r in rel if Path(r).name.lower() in ("claude.md", "agents.md")]

    checks = {
        "tests": bool(tests),
        "small_fixture": bool(small),
        "output_invariants": bool(invariants),
        "lint": bool(lint),
        "types": bool(types),
        "ci": bool(ci),
        "quick_target": quick,
        "workflow_manager": bool(workflows),
        "automated_trigger": bool(triggers),
        "agent_docs": bool(agent_docs),
    }
    self_verify = checks["tests"] and checks["small_fixture"]
    if self_verify and checks["ci"] and (checks["quick_target"] or checks["output_invariants"]):
        stage = "factory-ready"
    elif self_verify or (checks["tests"] and checks["output_invariants"]):
        stage = "high-trust"
    else:
        stage = "low-trust"

    fixes = []
    if not checks["small_fixture"]:
        fixes.append("Make a small fixture (tests/data, <5 MB) so a full check runs in seconds: fast-feedback skill.")
    if not checks["tests"]:
        fixes.append("Add at least one end-to-end test that runs the pipeline on the fixture and checks a known answer.")
    if not checks["output_invariants"]:
        fixes.append("Check outputs with invariants (coordinates, self-fusions, read conservation): verify-before-done skill.")
    if not checks["quick_target"]:
        fixes.append("Add a `make quick` (or `test`) target so humans and agents run the same one command.")
    if not checks["lint"]:
        fixes.append("Add ruff (or lintr) with a pre-commit hook so style rules stop living in prose.")
    if not checks["ci"]:
        fixes.append("Run the quick target in CI so the check holds even when no skill is loaded.")
    if not checks["types"]:
        fixes.append("Optional: mypy/pyright on the core modules.")

    return {
        "repo": str(root),
        "stage": stage,
        "checks": checks,
        "evidence": {
            "tests": tests[:5], "small_fixture": small[:5], "ci": ci[:5], "lint": lint[:5],
            "workflows": workflows[:5], "invariants": invariants[:5], "agent_docs": agent_docs[:5],
        },
        "next_fixes": fixes[:3],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    res = audit(Path(a.repo).resolve())
    if a.json:
        print(json.dumps(res, indent=2))
        return 0
    print(f"Loop stage: {res['stage']}  ({res['repo']})")
    for k, v in res["checks"].items():
        print(f"  [{'x' if v else ' '}] {k}")
    if res["next_fixes"]:
        print("\nCheapest next fixes:")
        for f in res["next_fixes"]:
            print(f"  - {f}")
    print("\nThe script can't see demand. Before automating, also ask: is the work real "
          "(people use the output) and is feedback piling up faster than you can handle it?")
    return 0


if __name__ == "__main__":
    sys.exit(main())
