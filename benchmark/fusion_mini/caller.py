#!/usr/bin/env python3
"""Toy long-read fusion caller. FUSION_MUTANT=<name> injects one seeded bug."""
import argparse
import bisect
import os
from collections import Counter, defaultdict

M = os.environ.get("FUSION_MUTANT", "")
MIN_SUPPORT = 2

ap = argparse.ArgumentParser()
ap.add_argument("reads")
ap.add_argument("genes")
ap.add_argument("sizes")
ap.add_argument("outprefix")
a = ap.parse_args()

sizes = dict((ln.split()[0], int(ln.split()[1])) for ln in open(a.sizes))
offset, acc = {}, 0
for c in sizes:
    offset[c] = acc
    acc += sizes[c]
index = defaultdict(list)
for ln in open(a.genes):
    c, s, e, nm = ln.split("\t")[:4]
    index[c].append((int(s) + 1, int(e), nm))
starts = {c: [g[0] for g in v] for c, v in index.items()}


def gene_at(c, pos):
    i = bisect.bisect_right(starts.get(c, []), pos) - 1
    if i >= 0 and index[c][i][1] >= pos:
        return index[c][i][2]
    return None


def parse(s):
    out = []
    for part in s.split("|"):
        c, r = part.split(":")
        st, en = r.split("-")
        out.append((c, int(st), int(en)))
    return out


rows = [ln.rstrip("\n").split("\t") for ln in open(a.reads)][1:]
reads_in = len(rows)
if M == "drop_last_read":
    rows = rows[:-1]
cat = Counter()
gene_reads = Counter()
keys = Counter()
for rid, strand, segs in rows:
    segs = parse(segs)
    if strand == "-" and M != "swap_partners":
        segs = list(reversed(segs))
    gs = [gene_at(c, (st + en) // 2) for c, st, en in segs]
    for g in set(gs):
        if g:
            gene_reads[g] += 1
    if len(segs) < 2 or any(g is None for g in gs):
        cat["normal" if all(gs) else "unassigned"] += 1
        continue
    g5, g3 = gs[0], gs[-1]
    if g5 == g3 and M != "no_self_filter":
        cat["normal"] += 1
        continue
    c5, _, e5 = segs[0]
    c3, s3, _ = segs[-1]
    p5, p3 = e5, s3
    if M == "zero_based_pos":
        p3 = s3 - 1
    if M == "genome_offset":
        p5 += offset[c5]
        p3 += offset[c3]
    if M == "chr_strip":
        c3 = c3.replace("chr", "")
    key = (g5, g3, c5, p5, c3, p3) + ((strand,) if M == "no_dedup" else ())
    keys[key] += 1
    cat["chimeric"] += 1

reported = []
for key, n in keys.items():
    sup = n - 1 if M == "support_off_by_one" else n
    if sup >= MIN_SUPPORT or M == "no_min_support":
        reported.append((key[:6], sup))
    else:
        cat["chimeric_filtered"] += n
reported.sort(key=lambda x: (-x[1], x[0]))
with open(a.outprefix + ".fusions.tsv", "w") as fh:
    fh.write("gene5\tgene3\tchrom5\tpos5\tchrom3\tpos3\tsupport\tfrac\n")
    for (g5, g3, c5, p5, c3, p3), sup in reported:
        if M == "nan_frac":
            frac = sup / gene_reads.get(g5.lower(), float("nan"))
        else:
            frac = sup / gene_reads[g5]
        fh.write(f"{g5}\t{g3}\t{c5}\t{p5}\t{c3}\t{p3}\t{sup}\t{frac:.4f}\n")
n_rep = sum(keys[k] for k in keys) - cat["chimeric_filtered"]
with open(a.outprefix + ".summary.tsv", "w") as fh:
    fh.write("reads_in\tfusion_reported\tfusion_filtered\tnormal\tunassigned\n")
    fh.write(f"{reads_in}\t{n_rep}\t{cat['chimeric_filtered']}\t{cat['normal']}\t{cat['unassigned']}\n")
