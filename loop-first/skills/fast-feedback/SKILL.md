---
name: fast-feedback
description: When a pipeline, notebook or analysis takes minutes or hours per run, build a seeded small fixture (FASTQ/TSV/BED downsample that keeps known positives) and one quick command, so each edit can be checked in seconds. Use before iterating on slow bioinformatics code.
---

# Shorten the feedback loop

"It's all about the more cycles you get." A bike teaches you in days because every fall
tells you what went wrong; a course teaches you in months because you wait for the exam.
An agent iterating on a pipeline that takes an hour per run gets one lesson an hour.

## Steps

1. **Measure the loop.** Time one run of the step you're changing. If it's under about
   30 seconds, you don't need this skill.
2. **Make a fixture that still contains the answer.** Downsample with a fixed seed and
   force in the records that carry known positives (spiked-in fusions, truth variants,
   a few marker genes):

   ```bash
   python3 scripts/make_fixture.py fastq reads.fq.gz tests/data/reads.small.fq -n 2000 --seed 1 --keep-ids truth_read_ids.txt
   python3 scripts/make_fixture.py table counts.tsv tests/data/counts.small.tsv -n 500 --header
   python3 scripts/make_fixture.py bed peaks.bed tests/data/chr21.bed --region chr21
   ```

   `scripts/` is the folder next to this SKILL.md. The same seed gives a byte-identical
   fixture, so results can be compared across edits.
3. **Give it one command.** Add a `quick` target to the Makefile (or a Snakemake config
   pointing at the fixture) that runs the pipeline on the fixture and then the checks
   from `verify-before-done`. Humans and agents should use the same command.
4. **Expose the logs.** Send tool stderr to a file the agent can read
   (`logs/quick.log`) rather than a terminal it can't see. "Give agents the same tools as
   people, like logs."
5. **Report the new loop time** next to the old one.

Ask before writing fixtures over 5 MB into the repo, and never commit patient-derived
reads; use synthetic or public data for fixtures that leave the lab.
