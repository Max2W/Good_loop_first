---
name: verify-before-done
description: Before saying a pipeline, script or analysis change is done, run it on a small fixture and check its outputs with invariant checks (BED/GTF/VCF/FASTQ/fusion tables/count matrices, read conservation). Use whenever you changed code that writes genomic or tabular results.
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
   not check. Never write "done" or "works" on the strength of a clean exit alone.

## When a check fails

Fix the code, not the check. If the invariant is genuinely wrong for this data (for
example intragenic fusions are expected), pass the flag (`--allow-intragenic`,
`--allow-float`) and say why in your report.

## When you catch the same bug twice

Don't add another sentence to CLAUDE.md. Turn the check into a test in the repo (the
`push-checks-up` skill explains how), so it runs in CI even when this skill is not loaded.
