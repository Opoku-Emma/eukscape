"""run_dbcan overview: CAZy families per protein. v5 overview.tsv gives them in "Recommend Results" ("|"-separated);
for v4 overview.txt the families reported by at least min_tools tool columns are kept (a per-family vote, not
run_dbcan 5's per-protein rule, so v4 and v5 samples are close but not strictly comparable)."""

import gzip
import os
from collections import Counter
from pathlib import Path

import polars as pl

from eukscape.errors import InputError
from eukscape.parsers.features import NONE_VALUES, cazy_family

## === START: Columns === ##
GENE = "Gene ID"
RECOMMEND = "Recommend Results"
# Tool columns across run_dbcan versions (v5: dbCAN_hmm; v4: HMMER; v2-3: eCAMI, Hotpep).
TOOL_COLUMNS = ("dbCAN_hmm", "HMMER", "dbCAN_sub", "eCAMI", "Hotpep", "DIAMOND")
## === END: Columns === ##


## === START: Detection === ##
def header(path: Path) -> list[str]:
    """Column names from the first line (plain or gzipped)."""
    with (gzip.open(path, "rt") if str(path).endswith(".gz") else open(path)) as handle:
        return handle.readline().rstrip("\r\n").split("\t")


def detect(path: Path) -> str:
    """Version label: 5 (Recommend Results present) or 4 (tool columns only); else raises InputError."""
    if os.path.getsize(path) == 0:
        raise InputError(f"{path}: empty file (0 bytes), as a killed run_dbcan job leaves; rerun it, or leave the "
                         "dbcan cell blank if run_dbcan was not run for this sample")
    columns = header(path)
    if GENE not in columns:
        raise InputError(f"{path}: no '{GENE}' column; is this a run_dbcan overview file?")
    if RECOMMEND in columns:
        return "5"
    if any(c in columns for c in TOOL_COLUMNS):
        return "4"
    raise InputError(f"{path}: neither '{RECOMMEND}' nor any tool column ({', '.join(TOOL_COLUMNS)})")
## === END: Detection === ##


## === START: run_dbcan 5 ID cleaning === ##
# run_dbcan 5 (dbcan/IO/fasta.py, clean_sequence_id) renames input IDs before searching and keeps no map: first
# token, "|" -> "-" if the ID contains JGI, cut to 80 characters, then _1, _2 ... on collisions. MetaEuk headers are
# all longer than 80, so every one is cut; id_map replays the rule over the FASTA in order to undo it.
ID_MAX_LENGTH = 80


def clean_id(raw_id: str, max_len: int = ID_MAX_LENGTH) -> str:
    """run_dbcan 5's cleaned form of one ID, before collision suffixes."""
    rid = raw_id.split()[0] if raw_id.strip() else raw_id
    if "JGI" in rid.upper():
        rid = rid.replace("|", "-")
    return rid[:max_len]


def id_map(protein_ids) -> dict[str, str | None]:
    """run_dbcan 5 ID -> FASTA protein ID, for IDs in FASTA order; None where two proteins end up with one ID."""
    mapping, used = {}, set()
    for original in protein_ids:
        new = clean_id(original)
        # As run_dbcan: only a changed ID gets a suffix, the first free _N.
        if new in used and new != original:
            suffix = 1
            while f"{new}_{suffix}" in used:
                suffix += 1
            new = f"{new}_{suffix}"
        used.add(new)
        mapping[new] = None if new in mapping else original
    return mapping
## === END: run_dbcan 5 ID cleaning === ##


## === START: Families === ##
def families_v5(cell: str | None) -> set[str]:
    """Families of a v5 Recommend Results cell."""
    if cell is None or cell in NONE_VALUES:
        return set()
    return {cazy_family(n) for n in cell.split("|") if n.strip() not in NONE_VALUES}


def families_v4(cells: list[str | None], min_tools: int) -> set[str]:
    """Families reported by at least min_tools of a v4 row's tool cells ("+"-separated, ranges in brackets)."""
    votes = Counter()
    for cell in cells:
        if cell is None or cell in NONE_VALUES:
            continue
        votes.update({cazy_family(n) for n in cell.split("+") if n.strip() not in NONE_VALUES})
    return {family for family, n in votes.items() if n >= min_tools}


def read(path: Path, min_tools: int = 2) -> tuple[pl.DataFrame, str]:
    """(one row per protein and family: protein_id, family; version label)."""
    version = detect(path)
    out_schema = {"protein_id": pl.String, "family": pl.String}
    table = pl.read_csv(path, separator="\t", quote_char=None, infer_schema=False)
    tools = [c for c in TOOL_COLUMNS if c in table.columns]
    pairs = []
    for row in table.iter_rows(named=True):
        if version == "5":
            families = families_v5(row[RECOMMEND])
        else:
            families = families_v4([row[c] for c in tools], min_tools)
        pairs.extend((row[GENE], f) for f in families)
    return pl.DataFrame(pairs, schema=out_schema, orient="row").unique(), version
## === END: Families === ##
