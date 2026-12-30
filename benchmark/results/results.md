# loop-first benchmark results

## 1. Seeded bugs in a toy fusion caller (3 datasets x 50,000 reads)

| bug | ran OK? (baseline catches) | invariants catch | truth set catches | first invariant error |
|---|---|---|---|---|
| clean | 0/3 | 0/3 | 0/3 |  |
| swap_partners | 0/3 | 0/3 | 3/3 |  |
| no_self_filter | 0/3 | 3/3 | 3/3 | error: line 2: self-fusion G0003--G0003 |
| support_off_by_one | 0/3 | 0/3 | 0/3 |  |
| genome_offset | 0/3 | 3/3 | 3/3 | error: line 2: pos5=8821402 beyond chr4 length 3000000 |
| no_dedup | 0/3 | 3/3 | 0/3 | error: line 7: duplicate fusion ('G0144', 'G0015', 'chr4', '1321402',  |
| no_min_support | 0/3 | 0/3 | 3/3 |  |
| drop_last_read | 0/3 | 3/3 | 0/3 | error: line 2: reads_in 50000 != sum of ['fusion_reported', 'fusion_fi |
| nan_frac | 0/3 | 3/3 | 0/3 | error: line 2: column 'frac' is nan |
| zero_based_pos | 0/3 | 0/3 | 3/3 |  |
| chr_strip | 0/3 | 3/3 | 3/3 | error: line 2: contig '1' not in genome sizes |

Totals over 30 bug runs: baseline 0, invariants 18, truth 18, invariants or truth 27. Clean runs flagged: 0.

## 2. Fast feedback: fixture vs full data

- Full: 400,000 reads, 1.16 s per run.
- Fixture: 4,056 reads (truth reads forced in), 0.034 s per run, 33.9x faster; built in 0.23 s.
- Same seed gives identical fixture: True.
- Same catch/miss verdict as the full data for 11 of 11 versions (clean + 10 bugs).

## 3. loop_audit on toy repos

- bare_scripts: expected low-trust, got low-trust
- tests_only: expected low-trust, got low-trust
- full_loop: expected factory-ready, got factory-ready

## 4. pyramid_audit on a labelled CLAUDE.md (22 rules)

- Rules found: 19/22; layer matches my label: 18/22.
- Misses: Add type hints (label static, got None); Never report a fusion where both (label test, got prose); Ask before deleting (label prose, got None); Explain statistical choices (label prose, got None)

## 5. Context cost

- The plugin's 6 skills load about 383 tokens of descriptions into every conversation (chars/4 estimate; manual-only skills cost nothing).
