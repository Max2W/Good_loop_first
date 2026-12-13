#!/usr/bin/env python3
"""make_fixture: seeded, reproducible downsampling for fast test loops.

  make_fixture.py fastq IN.fastq[.gz] OUT.fastq -n 2000 [--seed 1] [--keep-ids ids.txt]
  make_fixture.py table IN.tsv OUT.tsv -n 500 [--seed 1] [--keep-ids ids.txt] [--id-col 0] [--header]
  make_fixture.py bed IN.bed OUT.bed --region chr21 [-n 1000]

Reservoir sampling keeps memory flat on large inputs. --keep-ids forces records whose
id is listed (e.g. reads supporting known fusions) into the fixture so it still contains a
known answer. Output order follows input order, so the same seed gives a byte-identical file.
"""
from __future__ import annotations

import argparse
import gzip
import random
import sys
from pathlib import Path


def op(path: str, mode: str):
    return gzip.open(path, mode + "t") if path.endswith(".gz") else open(path, mode + "t")


def load_ids(path: str | None) -> set[str]:
    if not path:
        return set()
    return {ln.strip().split()[0] for ln in open(path) if ln.strip()}


def reservoir(items, n: int, rng: random.Random, forced):
    """Keep all forced items plus a uniform sample of n others; return in input order."""
    keep_forced, pool = [], []
    seen = 0
    for idx, (key, payload) in enumerate(items):
        if key in forced:
            keep_forced.append((idx, payload))
            continue
        seen += 1
        if len(pool) < n:
            pool.append((idx, payload))
        else:
            j = rng.randrange(seen)
            if j < n:
                pool[j] = (idx, payload)
    return [p for _, p in sorted(keep_forced + pool)], seen + len(keep_forced)


def fastq_records(path: str):
    with op(path, "r") as fh:
        while True:
            h = fh.readline()
            if not h:
                return
            rec = h + fh.readline() + fh.readline() + fh.readline()
            yield h[1:].split()[0], rec


def table_records(path: str, id_col: int, header: bool, out):
    with op(path, "r") as fh:
        if header:
            out.append(fh.readline())
        for line in fh:
            if line.startswith("#") or not line.strip():
                continue
            yield line.split("\t")[id_col].strip(), line


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=["fastq", "table", "bed"])
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("-n", type=int, default=1000, help="records to sample (besides forced ones)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--keep-ids")
    ap.add_argument("--id-col", type=int, default=0)
    ap.add_argument("--header", action="store_true")
    ap.add_argument("--region", help="bed: keep only this contig (before sampling)")
    a = ap.parse_args(argv)

    rng = random.Random(a.seed)
    forced = load_ids(a.keep_ids)
    head: list[str] = []
    if a.kind == "fastq":
        items = fastq_records(a.input)
    elif a.kind == "table":
        items = table_records(a.input, a.id_col, a.header, head)
    else:
        def bed_items():
            for line in op(a.input, "r"):
                if line.startswith(("#", "track", "browser")) or not line.strip():
                    continue
                f = line.split("\t")
                if a.region and f[0] != a.region:
                    continue
                key = f[3].strip() if len(f) > 3 else f"{f[0]}:{f[1]}-{f[2]}"
                yield key, line
        items = bed_items()
    kept, total = reservoir(items, a.n, rng, forced)
    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    with op(a.output, "w") as out:
        out.writelines(head)
        out.writelines(kept)
    print(f"{a.kind}: kept {len(kept)} of {total} records "
          f"({len(forced)} forced ids requested), seed {a.seed} -> {a.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
