#!/usr/bin/env python3
"""Synthetic long-read fusion dataset with a known truth set.

Writes OUTDIR/{genome.sizes, genes.bed, reads.tsv, truth.tsv, truth_read_ids.txt}.
reads.tsv: read_id, strand, segments (chrom:start-end|..., 1-based inclusive, in read order).
All genes are on the + strand; a '-' read lists its segments 3'->5' (read order).
"""
import argparse
import random
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("outdir")
ap.add_argument("--reads", type=int, default=50000)
ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--fusions", type=int, default=8)
a = ap.parse_args()
rng = random.Random(a.seed)
out = Path(a.outdir)
out.mkdir(parents=True, exist_ok=True)

sizes = {f"chr{i}": 2_000_000 + 250_000 * i for i in range(1, 6)}
(out / "genome.sizes").write_text("".join(f"{c}\t{s}\n" for c, s in sizes.items()))

genes = []  # (chrom, start, end, name) 1-based inclusive
gid = 0
for c, s in sizes.items():
    pos = 20_000
    while pos + 60_000 < s:
        length = rng.randint(8_000, 40_000)
        gid += 1
        genes.append((c, pos, pos + length - 1, f"G{gid:04d}"))
        pos += length + rng.randint(15_000, 60_000)
with open(out / "genes.bed", "w") as fh:
    for c, st, en, nm in genes:
        fh.write(f"{c}\t{st - 1}\t{en}\t{nm}\t0\t+\n")


def seg(c, st, en):
    return f"{c}:{st}-{en}"


def inside(g, minlen=300):
    c, st, en, _ = g
    x = rng.randint(st, en - minlen)
    return c, x, min(en, x + rng.randint(minlen, 3000))


reads, truth_ids = [], []
n = 0


def add(strand, segs, truth=False):
    global n
    n += 1
    rid = f"r{n:07d}"
    ordered = segs if strand == "+" else list(reversed(segs))
    reads.append((rid, strand, "|".join(seg(*s) for s in ordered)))
    if truth:
        truth_ids.append(rid)


truth = []
pairs = rng.sample(range(len(genes)), 2 * a.fusions)
for k in range(a.fusions):
    g5, g3 = genes[pairs[2 * k]], genes[pairs[2 * k + 1]]
    bp5 = rng.randint(g5[1] + 1000, g5[2] - 500)
    bp3 = rng.randint(g3[1] + 500, g3[2] - 1000)
    support = rng.randint(3, 12)
    truth.append((g5[3], g3[3], g5[0], bp5, g3[0], bp3, support))
    for _ in range(support):
        s5 = (g5[0], max(g5[1], bp5 - rng.randint(300, 2500)), bp5)
        s3 = (g3[0], bp3, min(g3[2], bp3 + rng.randint(300, 2500)))
        add(rng.choice("+-"), [s5, s3], truth=True)
# single-read chimeric noise (should be filtered at min support 2)
for _ in range(max(10, a.reads // 2000)):
    g5, g3 = rng.sample(genes, 2)
    b5 = rng.randint(g5[1] + 400, g5[2] - 400)
    b3 = rng.randint(g3[1] + 400, g3[2] - 400)
    add(rng.choice("+-"), [(g5[0], b5 - 400, b5), (g3[0], b3, b3 + 400)])
while n < a.reads:
    r = rng.random()
    g = rng.choice(genes)
    if r < 0.80:
        add(rng.choice("+-"), [inside(g)])
    elif r < 0.93:  # spliced read: two segments in the same gene
        c, st, en, _ = g
        mid = (st + en) // 2
        add(rng.choice("+-"), [(c, st + 100, mid - 2000), (c, mid + 2000, min(en, mid + 4000))])
    else:  # intergenic
        c = rng.choice(list(sizes))
        x = rng.randint(1, 15_000)
        add(rng.choice("+-"), [(c, x, x + 500)])
rng.shuffle(reads)
with open(out / "reads.tsv", "w") as fh:
    fh.write("read_id\tstrand\tsegments\n")
    for r in reads:
        fh.write("\t".join(r) + "\n")
with open(out / "truth.tsv", "w") as fh:
    fh.write("gene5\tgene3\tchrom5\tpos5\tchrom3\tpos3\tsupport\n")
    for t in truth:
        fh.write("\t".join(map(str, t)) + "\n")
(out / "truth_read_ids.txt").write_text("\n".join(truth_ids) + "\n")
print(f"{len(reads)} reads, {len(genes)} genes, {len(truth)} truth fusions -> {out}")
