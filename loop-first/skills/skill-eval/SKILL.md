---
name: skill-eval
description: Check whether a Claude Code skill actually helps by running the same tasks with and without it (agent A works, agent B grades against a rubric), and rerun when the model changes. Use when writing, changing or pruning skills, or deciding whether a skill is worth its context cost.
---

# Eval a skill before you keep it

Every installed skill's description loads into every conversation. "If you have a
thousand skills ... every conversation is now paying this token cost." So a skill has to
earn its place, and the only way to know is to measure it.

## Protocol

1. **Write 3 to 10 tasks** that the skill should change the outcome of, plus 2 where it
   shouldn't trigger. Each task is a folder with a starting repo state and `task.md`.
2. **Write a rubric** with yes/no items an independent grader can check from the
   transcript and the final files (see `rubric.example.md`). Prefer items a script can
   check (tests pass, file exists, invariant check was run) over taste.
3. **Run A/B.** Same model, same tasks, with and without the skill, at least 2 runs each:

   ```bash
   bash scripts/ab_run.sh tasks/ results/ --plugin-dir /path/to/plugin --runs 2
   ```

   This uses `claude -p` in throwaway copies of each task folder, and so it uses the
   person's Claude usage: say roughly how many runs it will make before you start.
4. **Grade.** A second agent, which never saw the skill text, scores each transcript with
   the rubric. Report per-item pass rates for A and B, tokens and wall time.
5. **Decide**: keep the skill if it wins on the rubric by more than run-to-run noise;
   delete it or shorten its description if it doesn't. Rerun when the model changes.

Don't install or publish the skill being evaluated as part of this; evaluation runs only
in temporary folders.
