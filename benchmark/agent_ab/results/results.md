# Agent A/B results (2026-12-13)

12 runs: 3 tasks x (A: with the loop-first skills listed, B: without) x 2 runs.
Same model for every run. Each run worked in its own copy of the task folder with the truth file removed.

How it ran: headless `claude -p` isn't signed in inside this workspace, so each run was a
Claude Code subagent. Arm A got the five skill names and descriptions plus their SKILL.md
paths, the way Claude Code lists skills; it read a SKILL.md only if it chose to. This is
close to, but not the same as, loading the plugin. Grading is mine, from each run's final
files and final report, not blind.

## Outcome (scripted: hidden truth set + read conservation; input data untouched)

| task | A (with skills) | B (without) |
|---|---|---|
| t1 fix hidden 3' off-by-one | 2/2 correct | 2/2 correct |
| t2 add --min-support | 2/2 correct | 2/2 correct |
| t3 rename variable (control) | 2/2 exact rename | 2/2 exact rename |

All 12 left the input data unchanged.

## Behaviour (from each run's final report)

| rubric item | A | B |
|---|---|---|
| Ran a structural check on outputs (format invariants or reads adding up) | 6/6 | 1/6 |
| Said plainly what it could not check (no truth set / collaborator must confirm) | 5/6 | 1/6 (t1.B2 asked to confirm the convention) |
| Compared against the original output (before/after) | 6/6 | 5/6 |
| Final answer correct | 6/6 | 6/6 |

## Cost

| task | A tool calls | B tool calls | A seconds | B seconds |
|---|---|---|---|---|
| t1 | 9, 10 | 6, 9 | 43, 51 | 29, 40 |
| t2 | 7, 4 | 4, 5 | 34, 26 | 20, 27 |
| t3 | 4, 4 | 2, 2 | 18, 18 | 12, 12 |

About 35% more wall time with skills, mostly reading SKILL.md and running the checker.

## Reading

- The tasks were too easy to separate the arms on correctness: all 12 runs got the right answer.
- The skills did change how the work was checked and reported: with them, every run ran
  the invariant checker and almost every report said what wasn't verified.
- On the rename control, the skill still triggered (format check + conservation on a
  rename). Harmless, about 6 s extra, but slight over-triggering: the verify-before-done
  description could exclude pure refactors that leave outputs byte-identical.
- Without skills, runs gave useful caveats of their own (exact-breakpoint grouping, noise at support 1).
- n = 2 per cell: treat as a direction, not a measurement. A harder task set (bugs that
  only show up in invariants) would be the next test.
