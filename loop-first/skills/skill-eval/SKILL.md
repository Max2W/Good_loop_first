---
name: skill-eval
description: Check whether a skill or rule file actually helps by running the same tasks with and without it and grading blind. Run by hand with /loop-first:skill-eval.
disable-model-invocation: true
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

## Evaluating a rule file (CLAUDE.md, AGENTS.md)

Use three arms that differ only in the text: **full** (everything), **lean** (only what these
tasks need) and **bare** (the minimum). Put each arm's files in a folder and run:

```bash
bash scripts/ab_run.sh tasks/ results/ --overlay full=arms/full --overlay lean=arms/lean --overlay bare=arms/bare --runs 3
```

1. **Write the rule for deciding before you run anything**, for example "keep the full set
   only if it scores at least 2 points higher". Otherwise it's easy to argue for any result.
2. **Check the transcripts** for which files were opened. A file no run opened is a candidate
   for deletion. Discard any run that saw another arm's files or the answers.
3. **Grade blind.** `ablation.py blind` copies the results under random names, without git
   history or the rule files that would give the arm away. Give the judge only that folder.
   Prefer scripted checks, and a judge from a different model family if you have one.
4. **Apply the rule:**

   ```bash
   python3 scripts/ablation.py blind results/ blinded/ --key key.tsv
   python3 scripts/ablation.py decide scores.tsv --big full --small lean --margin 2
   ```

   `scores.tsv` has the columns `arm`, `task`, `run`, `score` and optionally `failed_checks`.
   With fewer than three runs per task and arm it answers INCONCLUSIVE.
5. **Turn failures that repeat across runs into a check**, not a new sentence.

Two tasks and three runs only detect large differences. Say so in the report.

Don't install or publish the skill being evaluated as part of this; evaluation runs only
in temporary folders.
