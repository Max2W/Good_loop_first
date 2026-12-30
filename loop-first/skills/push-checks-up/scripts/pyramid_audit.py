#!/usr/bin/env python3
"""pyramid_audit: find prose rules that could be enforced by a cheaper layer.

Scans CLAUDE.md / AGENTS.md / rules / SKILL.md files, pulls out rule-like lines, and
suggests where each one belongs on the "poteto pyramid" (cheapest first):

  codebase   - encode it in an API, helper, config or refactor so the mistake can't be written
  static     - lint, formatter, type checker, pre-commit hook, CI gate
  test       - a test, assertion or invariant check on outputs
  prose      - genuinely needs judgment; keep it as a rule or skill

It also estimates the always-loaded token cost (CLAUDE.md files + every skill's
name/description), the cost Lauren Tan warns about.

Usage: pyramid_audit.py [PATH ...] [--json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

RULE_HINT = re.compile(
    r"\b(must|never|always|don'?t|do not|should|avoid|prefer|make sure|ensure|only|instead of|use \w+ (?:not|instead))\b",
    re.IGNORECASE,
)

# Ordered: the first layer whose pattern matches wins. Cheapest enforcement first.
LAYERS: list[tuple[str, str, re.Pattern]] = [
    ("static", "pre-commit / CI hook", re.compile(
        r"\b(commit|push|secret|api key|token|credential|large files?|\.gitignore|git add|lfs)\b", re.IGNORECASE)),
    ("static", "linter / formatter / type checker", re.compile(
        r"\b(format|black|ruff|flake8|lint|pep ?8|import|unused|line length|type hints?|typing|mypy|"
        r"f-strings?|snake_case|camelcase|naming|docstrings?|print\(|print statements|trailing|quote style|"
        r"wildcard|star import|tabs|indent)\b", re.IGNORECASE)),
    ("codebase", "helper / config / API so the wrong thing can't be written", re.compile(
        r"\b(hard-?code\w*|absolute paths?|pathlib|os\.path|config|wrapper|helper|go through|"
        r"don'?t call|directly|use the \w+ (function|module|class)|utils?|logger|logging module|"
        r"random seed|seed|set_seed|reference genome|genome build|hg19|hg38|grch3[78])\b", re.IGNORECASE)),
    ("test", "test / assertion / invariant on outputs", re.compile(
        r"\b(0-based|1-based|zero-based|one-based|coordinates?|half-open|off-by-one|sorted|unique|"
        r"duplicates?|non-?negative|negative|nan|null|missing values?|sum|conserv\w*|header|schema|columns?|"
        r"breakpoints?|strand|support|counts?|bed|gtf|vcf|fastq|bam|output must|should equal|"
        r"check that|validate|verify|edge case|regression|tests?)\b", re.IGNORECASE)),
]

ALWAYS_LOADED = {"claude.md", "agents.md", "claude.local.md"}


def iter_files(paths: list[str]):
    for p in map(Path, paths):
        if p.is_file():
            yield p
        elif p.is_dir():
            for f in sorted(p.rglob("*.md")):
                low = f.name.lower()
                if low in ALWAYS_LOADED or low == "skill.md" or "rules" in f.parts:
                    yield f


def split_rules(text: str) -> list[str]:
    out = []
    in_code = False
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code or not line or line.startswith(("#", "---", "|")):
            continue
        line = re.sub(r"^([-*+]|\d+[.)])\s+", "", line)
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z])", line):
            if RULE_HINT.search(sent) and len(sent) > 12:
                out.append(sent.strip())
    return out


def classify(rule: str) -> tuple[str, str]:
    for layer, how, pat in LAYERS:
        if pat.search(rule):
            return layer, how
    return "prose", "keep as a rule or skill (needs judgment)"


def frontmatter_desc(text: str) -> str:
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return ""
    fm = m.group(1)
    if re.search(r"^disable-model-invocation:\s*true\s*$", fm, re.MULTILINE | re.IGNORECASE):
        return ""  # manual-only skill: its description is not loaded into context
    name = re.search(r"^name:\s*(.*)$", fm, re.MULTILINE)
    desc = re.search(r"^description:\s*(.*)$", fm, re.MULTILINE)
    return ((name.group(1) if name else "") + " " + (desc.group(1) if desc else "")).strip()


def tokens(s: str) -> int:
    return round(len(s) / 4)  # rough, model-agnostic


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", default=["."])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    rows, always_tokens, skill_desc_tokens = [], 0, 0
    for f in iter_files(a.paths):
        text = f.read_text(errors="replace")
        if f.name.lower() in ALWAYS_LOADED:
            always_tokens += tokens(text)
        elif f.name.lower() == "skill.md":
            skill_desc_tokens += tokens(frontmatter_desc(text))
        for r in split_rules(text):
            layer, how = classify(r)
            rows.append({"file": str(f), "rule": r, "layer": layer, "how": how})

    summary = {
        "rules": len(rows),
        "by_layer": {k: sum(1 for r in rows if r["layer"] == k) for k in ("codebase", "static", "test", "prose")},
        "always_loaded_tokens_est": always_tokens + skill_desc_tokens,
        "claude_md_tokens_est": always_tokens,
        "skill_description_tokens_est": skill_desc_tokens,
    }
    if a.json:
        print(json.dumps({"summary": summary, "rules": rows}, indent=2, ensure_ascii=False))
        return 0
    movable = len(rows) - summary["by_layer"]["prose"]
    print(f"{len(rows)} prose rules found; {movable} could move to a cheaper, enforced layer.")
    print(f"Always-loaded text: ~{summary['always_loaded_tokens_est']} tokens per conversation "
          f"(CLAUDE.md/AGENTS.md ~{always_tokens}, skill descriptions ~{skill_desc_tokens}).\n")
    for layer in ("codebase", "static", "test", "prose"):
        group = [r for r in rows if r["layer"] == layer]
        if not group:
            continue
        print(f"== {layer} ({len(group)}) ==")
        for r in group:
            print(f"- {r['rule'][:110]}\n    -> {r['how']}  [{Path(r['file']).name}]")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
