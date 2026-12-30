---
name: verify-before-done
description: Before saying a change is done, prove it on the real thing. Run pipelines on a small fixture with invariant checks (BED/GTF/VCF/FASTQ/fusion tables/counts, read conservation); drive apps and CLIs the way a user would and keep the evidence. Use whenever you changed code that produces results or that people use.
---

# Verify before done

"Exit code 0" is not evidence that a bioinformatics step worked. Most pipeline bugs are
silent: a breakpoint shifted by one, a self-fusion that slipped through, a read that fell
out of a demultiplex. This skill moves you from the low-trust loop (agent writes, human
finds the bug) to the high-trust loop (agent writes, agent verifies, then a human looks).

## When you have changed code that produces results

1. **Run on a fixture, not the full data.** Use the repo's small test data. If there is
   none, make one with the `fast-feedback` skill (`make_fixture.py`) before going further.
2. **Check structure with invariants.** Run the bundled checker on every output file:

   ```bash
   python3 scripts/bioinvariants.py check --type fusion out/fusions.tsv --genome ref.sizes
   python3 scripts/bioinvariants.py check --type bed out/*.bed --genome ref.sizes
   python3 scripts/bioinvariants.py check --type fastq out/demux/*.fastq
   python3 scripts/bioinvariants.py check --type counts out/counts.tsv
   python3 scripts/bioinvariants.py conserve --input in.fastq --outputs out/demux/*.fastq
   ```

   `scripts/` is the folder next to this SKILL.md. Types: bed, gtf, vcf, fastq, fusion,
   counts. `--genome` takes a two-column contig/length file (a `.fai` works). Exit code 1
   means a violation, and the output names the line.
3. **Check meaning with a known answer.** Structure checks miss bugs that keep a valid
   format, such as swapped 5'/3' partners or a missing support filter. If the fixture has a
   truth set (spiked-in fusions, known variants), compare against it. If it has none, say so.
4. **Only then report.** Say which fixture you ran, which checks passed, and what you could
   not check. Paste or link the evidence: the command and its output, not a summary of it. Never write "done" or "works" on the strength of a clean exit alone.

## When you have changed something people use

For an app, web page or command-line tool, passing tests are not proof either. A "save"
button can have green tests and an empty favourites list, because the tests never used a
real record. **Prove it empirically:**

1. Start the real thing and take the user's own path to the feature. Don't call internal
   functions or test-only endpoints.
2. Do the action with real-looking data, then look for its effect somewhere else: reload the
   page, open the list, read the file or the database row.
3. Keep the evidence: a screenshot before and after, or the terminal output.
4. Try one case that should fail or be empty.

If the same app will be changed again, write the route down once so the next agent doesn't
rediscover it: see `references/verification-map.md`.

## Check that the check can fail

A test that passes on broken code proves nothing. For each new test or check, break the
behaviour on purpose (or run it on the old code), see it fail, then restore the fix and see
it pass. Be suspicious of tests with no assertion, an empty input, or a mock standing in for
the very thing being tested.

## When a check fails

Fix the code, not the check. If the invariant is genuinely wrong for this data (for
example intragenic fusions are expected), pass the flag (`--allow-intragenic`,
`--allow-float`) and say why in your report.

## When you catch the same bug twice

Don't add another sentence to CLAUDE.md. Turn the check into a test in the repo (the
`push-checks-up` skill explains how), so it runs in CI even when this skill is not loaded.
