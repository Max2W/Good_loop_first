#!/usr/bin/env python3
"""bioinvariants: cheap, deterministic checks for common bioinformatics outputs.

Usage:
  bioinvariants.py check --type {bed,gtf,vcf,fastq,fusion,counts} FILE [--genome SIZES]
  bioinvariants.py conserve --input IN.fastq --outputs A.fastq B.fastq ... [--extra N]
  bioinvariants.py conserve --summary SUMMARY.tsv   (columns reads_in, and parts that must sum to it)

Exit code 0 = all invariants hold, 1 = at least one violation, 2 = usage/IO error.
Only the standard library is used, so it runs anywhere the pipeline runs.
"""
from __future__ import annotations

import argparse
import gzip
import math
import re
import sys
from pathlib import Path

MAX_SHOWN = 20


class Report:
    def __init__(self, label: str):
        self.label = label
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.records = 0

    def err(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    def emit(self) -> int:
        status = "FAIL" if self.errors else "PASS"
        print(f"[{status}] {self.label}: {self.records} records, "
              f"{len(self.errors)} violations, {len(self.warnings)} warnings")
        for e in self.errors[:MAX_SHOWN]:
            print(f"  error: {e}")
        if len(self.errors) > MAX_SHOWN:
            print(f"  ... {len(self.errors) - MAX_SHOWN} more errors")
        for w in self.warnings[:MAX_SHOWN]:
            print(f"  warn:  {w}")
        return 1 if self.errors else 0


def opener(path: str):
    p = Path(path)
    if p.suffix == ".gz":
        return gzip.open(p, "rt")
    return open(p, "rt")


def load_sizes(path: str | None) -> dict[str, int] | None:
    if not path:
        return None
    sizes: dict[str, int] = {}
    with opener(path) as fh:
        for line in fh:
            if not line.strip() or line.startswith("#"):
                continue
            parts = line.split()
            sizes[parts[0]] = int(parts[1])
    return sizes


def as_int(v: str) -> int | None:
    try:
        return int(v)
    except ValueError:
        return None


# ---------------------------------------------------------------- BED
def check_bed(path: str, sizes, rep: Report) -> None:
    for n, line in enumerate(opener(path), 1):
        if not line.strip() or line.startswith(("#", "track", "browser")):
            continue
        rep.records += 1
        f = line.rstrip("\n").split("\t")
        if len(f) < 3:
            rep.err(f"line {n}: fewer than 3 columns")
            continue
        s, e = as_int(f[1]), as_int(f[2])
        if s is None or e is None:
            rep.err(f"line {n}: start/end not integers ({f[1]!r}, {f[2]!r})")
            continue
        if s < 0:
            rep.err(f"line {n}: negative start {s}")
        if s >= e:
            rep.err(f"line {n}: start {s} >= end {e} (BED is 0-based, half-open)")
        if sizes is not None:
            if f[0] not in sizes:
                rep.err(f"line {n}: contig {f[0]!r} not in genome sizes")
            elif e > sizes[f[0]]:
                rep.err(f"line {n}: end {e} beyond {f[0]} length {sizes[f[0]]}")
        if len(f) >= 6 and f[5] not in "+-.":
            rep.err(f"line {n}: strand {f[5]!r} not in +-.")


# ---------------------------------------------------------------- GTF
def check_gtf(path: str, sizes, rep: Report) -> None:
    for n, line in enumerate(opener(path), 1):
        if not line.strip() or line.startswith("#"):
            continue
        rep.records += 1
        f = line.rstrip("\n").split("\t")
        if len(f) != 9:
            rep.err(f"line {n}: {len(f)} columns, GTF needs 9")
            continue
        s, e = as_int(f[3]), as_int(f[4])
        if s is None or e is None:
            rep.err(f"line {n}: start/end not integers")
            continue
        if s < 1:
            rep.err(f"line {n}: start {s} < 1 (GTF is 1-based)")
        if s > e:
            rep.err(f"line {n}: start {s} > end {e}")
        if f[6] not in "+-.":
            rep.err(f"line {n}: strand {f[6]!r}")
        if f[7] not in ("0", "1", "2", "."):
            rep.err(f"line {n}: frame {f[7]!r}")
        if "gene_id" not in f[8]:
            rep.err(f"line {n}: attributes lack gene_id")
        if f[2] in ("exon", "CDS", "transcript") and "transcript_id" not in f[8]:
            rep.err(f"line {n}: {f[2]} lacks transcript_id")
        if sizes is not None:
            if f[0] not in sizes:
                rep.err(f"line {n}: contig {f[0]!r} not in genome sizes")
            elif e > sizes[f[0]]:
                rep.err(f"line {n}: end {e} beyond {f[0]} length {sizes[f[0]]}")


# ---------------------------------------------------------------- VCF
ALLELE = re.compile(r"^([ACGTNacgtn*]+|<[^>]+>|\.|.*[\[\]].*)$")


def check_vcf(path: str, sizes, rep: Report) -> None:
    saw_header = False
    for n, line in enumerate(opener(path), 1):
        if line.startswith("##"):
            continue
        if line.startswith("#CHROM"):
            saw_header = True
            continue
        if not line.strip():
            continue
        rep.records += 1
        if not saw_header:
            rep.err(f"line {n}: record before #CHROM header")
            saw_header = True
        f = line.rstrip("\n").split("\t")
        if len(f) < 8:
            rep.err(f"line {n}: {len(f)} columns, VCF needs 8+")
            continue
        pos = as_int(f[1])
        if pos is None or pos < 1:
            rep.err(f"line {n}: POS {f[1]!r} not a positive integer")
        if not f[3] or not ALLELE.match(f[3]):
            rep.err(f"line {n}: REF {f[3]!r} invalid")
        for alt in f[4].split(","):
            if not ALLELE.match(alt):
                rep.err(f"line {n}: ALT {alt!r} invalid")
        if f[5] != ".":
            try:
                q = float(f[5])
                if math.isnan(q) or q < 0:
                    rep.err(f"line {n}: QUAL {f[5]!r}")
            except ValueError:
                rep.err(f"line {n}: QUAL {f[5]!r} not numeric")
        if sizes is not None and pos is not None:
            if f[0] not in sizes:
                rep.err(f"line {n}: contig {f[0]!r} not in genome sizes")
            elif pos > sizes[f[0]]:
                rep.err(f"line {n}: POS {pos} beyond {f[0]} length {sizes[f[0]]}")
    if not saw_header:
        rep.err("no #CHROM header line")


# ---------------------------------------------------------------- FASTQ
SEQ = re.compile(r"^[ACGTNacgtn]*$")


def iter_fastq(path: str):
    with opener(path) as fh:
        while True:
            h = fh.readline()
            if not h:
                return
            s, p, q = fh.readline(), fh.readline(), fh.readline()
            yield h.rstrip("\n"), s.rstrip("\n"), p.rstrip("\n"), q.rstrip("\n")


def check_fastq(path: str, sizes, rep: Report) -> None:
    seen: set[str] = set()
    for h, s, p, q in iter_fastq(path):
        rep.records += 1
        n = rep.records
        if not h.startswith("@"):
            rep.err(f"record {n}: header does not start with @")
            continue
        rid = h[1:].split()[0] if len(h) > 1 else ""
        if not rid:
            rep.err(f"record {n}: empty read id")
        elif rid in seen:
            rep.err(f"record {n}: duplicate read id {rid}")
        seen.add(rid)
        if not p.startswith("+"):
            rep.err(f"record {n}: third line is not +")
        if len(s) != len(q):
            rep.err(f"record {n} ({rid}): seq length {len(s)} != qual length {len(q)}")
        if not SEQ.match(s):
            rep.err(f"record {n} ({rid}): non-ACGTN bases")
        if any(ord(c) < 33 or ord(c) > 126 for c in q):
            rep.err(f"record {n} ({rid}): quality chars outside Phred+33 range")
        if len(s) == 0:
            rep.warn(f"record {n} ({rid}): empty read")


# ---------------------------------------------------------------- fusion table
ALIASES = {
    "gene5": ["gene5", "genea", "5p_gene", "gene_5p", "left_gene", "gene1"],
    "gene3": ["gene3", "geneb", "3p_gene", "gene_3p", "right_gene", "gene2"],
    "chrom5": ["chrom5", "chra", "5p_chrom", "left_chrom", "chr1", "chrom1"],
    "pos5": ["pos5", "posa", "5p_pos", "left_pos", "breakpoint1", "pos1"],
    "chrom3": ["chrom3", "chrb", "3p_chrom", "right_chrom", "chr2", "chrom2"],
    "pos3": ["pos3", "posb", "3p_pos", "right_pos", "breakpoint2", "pos2"],
    "support": ["support", "reads", "num_reads", "supporting_reads", "spanning_reads", "count"],
}


def resolve(header: list[str]) -> dict[str, int]:
    low = [h.strip().lower().lstrip("#") for h in header]
    out = {}
    for key, names in ALIASES.items():
        for nm in names:
            if nm in low:
                out[key] = low.index(nm)
                break
    return out


def check_fusion(path: str, sizes, rep: Report, allow_intragenic=False) -> None:
    fh = opener(path)
    header = fh.readline().rstrip("\n").split("\t")
    col = resolve(header)
    missing = [k for k in ("gene5", "gene3", "support") if k not in col]
    if missing:
        rep.err(f"header lacks columns {missing} (saw {header})")
        return
    seen: set[tuple] = set()
    for n, line in enumerate(fh, 2):
        if not line.strip():
            continue
        rep.records += 1
        f = line.rstrip("\n").split("\t")
        g5, g3 = f[col["gene5"]], f[col["gene3"]]
        if not g5 or not g3:
            rep.err(f"line {n}: empty gene name")
        if g5 == g3 and not allow_intragenic:
            rep.err(f"line {n}: self-fusion {g5}--{g3}")
        sup = f[col["support"]]
        sv = as_int(sup)
        if sv is None:
            try:
                fv = float(sup)
                rep.err(f"line {n}: support {sup!r} is not an integer" + (" (NaN)" if math.isnan(fv) else ""))
            except ValueError:
                rep.err(f"line {n}: support {sup!r} not numeric")
        elif sv < 1:
            rep.err(f"line {n}: support {sv} < 1 for a reported fusion")
        for side in ("5", "3"):
            ck, pk = f"chrom{side}", f"pos{side}"
            if pk in col:
                pv = as_int(f[col[pk]])
                if pv is None or pv < 1:
                    rep.err(f"line {n}: breakpoint {pk}={f[col[pk]]!r} not a positive integer")
                elif sizes is not None and ck in col:
                    c = f[col[ck]]
                    if c not in sizes:
                        rep.err(f"line {n}: contig {c!r} not in genome sizes")
                    elif pv > sizes[c]:
                        rep.err(f"line {n}: {pk}={pv} beyond {c} length {sizes[c]}")
        key = tuple(f[col[k]] for k in ("gene5", "gene3", "chrom5", "pos5", "chrom3", "pos3") if k in col)
        if key in seen:
            rep.err(f"line {n}: duplicate fusion {key}")
        seen.add(key)
        for i, v in enumerate(f):
            if v.lower() in ("nan", "inf", "-inf"):
                rep.err(f"line {n}: column {header[i]!r} is {v}")
    if rep.records == 0:
        rep.warn("no fusions reported (fine only if none expected)")


# ---------------------------------------------------------------- counts matrix
def check_counts(path: str, sizes, rep: Report, allow_float=False) -> None:
    fh = opener(path)
    header = fh.readline().rstrip("\n").split("\t")
    ncol = len(header)
    ids: set[str] = set()
    colsum = [0.0] * (ncol - 1)
    for n, line in enumerate(fh, 2):
        if not line.strip():
            continue
        rep.records += 1
        f = line.rstrip("\n").split("\t")
        if len(f) != ncol:
            rep.err(f"line {n}: {len(f)} columns, header has {ncol}")
            continue
        if f[0] in ids:
            rep.err(f"line {n}: duplicate feature id {f[0]}")
        ids.add(f[0])
        for j, v in enumerate(f[1:]):
            try:
                x = float(v)
            except ValueError:
                rep.err(f"line {n}, {header[j+1]}: {v!r} not numeric")
                continue
            if math.isnan(x) or math.isinf(x):
                rep.err(f"line {n}, {header[j+1]}: {v}")
                continue
            if x < 0:
                rep.err(f"line {n}, {header[j+1]}: negative count {v}")
            if not allow_float and x != int(x):
                rep.err(f"line {n}, {header[j+1]}: non-integer count {v}")
            colsum[j] += x
    for j, s in enumerate(colsum):
        if s == 0:
            rep.warn(f"sample {header[j+1]!r} has zero total counts")


# ---------------------------------------------------------------- conservation
def count_fastq(path: str) -> int:
    return sum(1 for _ in iter_fastq(path))


def conserve(args) -> int:
    rep = Report("read conservation")
    if args.summary:
        with opener(args.summary) as fh:
            header = fh.readline().rstrip("\n").split("\t")
            for n, line in enumerate(fh, 2):
                if not line.strip():
                    continue
                rep.records += 1
                row = dict(zip(header, line.rstrip("\n").split("\t")))
                if "reads_in" not in row:
                    rep.err("summary lacks reads_in column")
                    break
                parts = [k for k in header if k not in ("reads_in", "sample", "id")]
                total = sum(int(row[k]) for k in parts)
                if total != int(row["reads_in"]):
                    rep.err(f"line {n}: reads_in {row['reads_in']} != sum of {parts} = {total}")
        return rep.emit()
    n_in = count_fastq(args.input)
    n_out = sum(count_fastq(p) for p in args.outputs) + args.extra
    rep.records = n_in
    if n_in != n_out:
        rep.err(f"{n_in} reads in, {n_out} accounted for (outputs + extra {args.extra}); "
                f"{n_in - n_out} lost")
    return rep.emit()


CHECKS = {
    "bed": check_bed, "gtf": check_gtf, "vcf": check_vcf, "fastq": check_fastq,
    "fusion": check_fusion, "counts": check_counts,
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--type", required=True, choices=sorted(CHECKS))
    c.add_argument("files", nargs="+")
    c.add_argument("--genome", help="chrom sizes file: <contig> <length>")
    c.add_argument("--allow-intragenic", action="store_true")
    c.add_argument("--allow-float", action="store_true")
    k = sub.add_parser("conserve")
    k.add_argument("--input")
    k.add_argument("--outputs", nargs="*", default=[])
    k.add_argument("--extra", type=int, default=0, help="reads accounted for elsewhere (e.g. a reported filtered count)")
    k.add_argument("--summary")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "conserve":
            if not a.summary and not a.input:
                ap.error("conserve needs --summary or --input")
            return conserve(a)
        sizes = load_sizes(a.genome)
        rc = 0
        for f in a.files:
            rep = Report(f"{a.type} {f}")
            kw = {}
            if a.type == "fusion":
                kw["allow_intragenic"] = a.allow_intragenic
            if a.type == "counts":
                kw["allow_float"] = a.allow_float
            CHECKS[a.type](f, sizes, rep, **kw)
            rc |= rep.emit()
        return rc
    except (OSError, ValueError, IndexError) as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
