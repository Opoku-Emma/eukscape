"""MetaEuk predicted proteins: streamed FASTA to (protein_id, length, exons), plus bp counting for input contigs.
The header is target|contig|strand|bitscore|evalue|n_exons|low|high|exon_1|...|exon_n (MetaEuk 4-7)."""

import gzip
from collections.abc import Iterator
from pathlib import Path

import polars as pl

from metavisualize.errors import InputError

## === START: FASTA === ##
SCHEMA = {"protein_id": pl.String, "length": pl.Int64, "exons": pl.Int64}


def _open(path: Path):
    """Text handle on a plain or gzipped file."""
    return gzip.open(path, "rt") if str(path).endswith(".gz") else open(path)


def fasta_lengths(path: Path) -> Iterator[tuple[str, int]]:
    """(first header token, sequence length) per record; a trailing stop "*" is not counted."""
    name, length, last = None, 0, ""
    with _open(path) as handle:
        for line in handle:
            if line.startswith(">"):
                if name is not None:
                    yield name, length - (last == "*")
                tokens = line[1:].split(maxsplit=1)
                if not tokens:
                    raise InputError(f"{path}: empty FASTA header")
                name, length, last = tokens[0], 0, ""
            else:
                seq = line.strip()
                if seq:
                    length += len(seq)
                    last = seq[-1]
    if name is not None:
        yield name, length - (last == "*")


def exons_from_header(header: str) -> int | None:
    """Exon count from a MetaEuk header, or None when the header is not MetaEuk's (renamed)."""
    parts = header.split("|")
    if len(parts) < 9:
        return None
    try:
        n = int(parts[5])
    except ValueError:
        return None
    # The field count check rejects headers that merely contain "|".
    return n if n >= 1 and len(parts) == 8 + n else None


def read_proteins(path: Path) -> pl.DataFrame:
    """One row per protein: protein_id, length (aa), exons (null when the header was renamed)."""
    ids, lengths, exons = [], [], []
    for name, length in fasta_lengths(path):
        ids.append(name)
        lengths.append(length)
        exons.append(exons_from_header(name))
    table = pl.DataFrame({"protein_id": ids, "length": lengths, "exons": exons}, schema=SCHEMA)
    duplicated = table.filter(pl.col("protein_id").is_duplicated())["protein_id"].unique()
    if len(duplicated):
        raise InputError(f"{path}: {len(duplicated)} duplicate protein ID(s), e.g. {duplicated[0]}")
    return table
## === END: FASTA === ##


## === START: Input size === ##
def fasta_bp(path: Path) -> int:
    """Total sequence length of a (contig) FASTA."""
    return sum(length for _, length in fasta_lengths(path))
## === END: Input size === ##
