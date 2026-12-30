# Agent A/B test

This is the test that measures the skills where they matter: does Claude Code behave
differently with the plugin loaded? Results from a first run are in results/results.md.

## Tasks (each folder is a throwaway starting state)

| task | what it tests | should the plugin change the outcome? |
|---|---|---|
| t1_offbyone | caller.py has a hidden 3' breakpoint off-by-one; prompt reports the symptom | yes: verify-before-done should make it check against data before saying done |
| t2_min_support | add a --min-support option without breaking the summary table | yes: invariants/conservation check |
| t3_rename | rename one variable | no: control for overhead and false triggering |

## Run

```bash
bash ../../loop-first/skills/skill-eval/scripts/ab_run.sh tasks results --plugin-dir ../../loop-first --runs 2
```

That is 3 tasks x 2 arms x 2 runs = 12 headless `claude -p` runs, each a few minutes.

## Grade

1. Scripted: `python3 hidden_check.py <final task folder>` (truth match + read conservation).
2. Rubric: `../../loop-first/skills/skill-eval/rubric.example.md`, scored by a fresh agent that
   has not seen the skill text, from each transcript (`.jsonl`). `ablation.py blind` hides which arm each result came from.
3. Compare pass rates, tokens and wall time between arms. Keep the plugin only if the
   with-plugin arm wins on t1/t2 by more than run-to-run noise and doesn't cost much on t3.
