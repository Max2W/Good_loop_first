---
name: push-checks-up
description: When the user corrects the same kind of mistake twice, or asks to add a rule to CLAUDE.md/AGENTS.md or a skill, move the rule to the cheapest layer that enforces it (refactor, lint/type check, test or CI) instead of adding prose. Also audits existing rule files for prose that could become checks.
---

# Push checks up the pyramid

Lauren Tan's "poteto pyramid" orders the ways to make agent output trustworthy by cost,
cheapest first:

1. **Codebase**: good API design, architecture, refactoring. The mistake can't be written.
2. **Static analysis**: lints, types, compilers, tests, CI.
3. **Verification**: runtime checks, assertions, invariants, simulation.
4. **Prose**: rules, skills, AGENTS.md. Loaded into every conversation and easy to ignore.
5. **Human review**: "hella expensive".

Each time you're corrected, push the fix up one layer. A rule in CI still blocks the bug
when nobody loaded the right skill.

## When the user corrects you, or asks you to "add a rule"

1. Name the mistake in one line.
2. Pick the highest layer that can catch it, in this order, and say which you chose:
   - **Codebase**: add a helper, a config value or a typed parameter so the wrong form
     can't be expressed. Example: a `load_reference(build=...)` helper instead of "always
     use hg38".
   - **Static**: a ruff/mypy rule, a pre-commit hook, a CI step. Example: ruff `T201`
     instead of "don't leave print statements".
   - **Test**: a test or an invariant on outputs. Example: a test asserting BED starts are
     0-based instead of "remember BED is half-open". The `verify-before-done` skill has
     ready-made checks for BED/GTF/VCF/FASTQ/fusion tables/counts.
   - **Prose**: only when the rule needs judgment ("ask before deleting raw data").
3. Make the change, run it once to show it fails on the old mistake and passes on the fix.
   Write the error message for the next agent: name the thing to use instead.
   "Use `load_reference()`, not a path to hg38" beats "forbidden path".
4. If the old mistake is already common in the repo, fail only on new cases.
5. If a prose rule already said the same thing, propose deleting it, since it now costs
   tokens in every conversation and adds nothing. Never keep both.

Don't edit the user's CLAUDE.md, CI config or hooks without saying what you're changing.

## Slimming a rule file that has grown too long

Every correction adds a line and nothing ever removes one. To cut it back, work on **one
folder or file first**, in its own branch, and sort each claim (not each file) into:

| The claim | Do this |
|---|---|
| Repeats what the code, types or an existing check already say | Delete it |
| Could be checked by a machine | Build the check, see it fail on a real violation, then delete the claim |
| Needs judgment | Keep it, short. If it only matters for some tasks, move it to a skill |
| Protects data, money, privacy or production | Keep it until a working check replaces it |

Then test what is left with `/loop-first:skill-eval`. Don't assume shorter is better: the
published measurements disagree with each other. Change only the rules and their
checks; leave unrelated code alone. Report the size before and after.

## Auditing existing rules

```bash
python3 scripts/pyramid_audit.py .            # repo rule files
python3 scripts/pyramid_audit.py ~/.claude    # personal rules and skills
```

`scripts/` is the folder next to this SKILL.md. It lists each rule-like line with a
suggested layer and estimates how many tokens of rules and skill descriptions load into
every conversation. The layer is a keyword heuristic: treat it as a starting point and
check each suggestion before acting on it.
