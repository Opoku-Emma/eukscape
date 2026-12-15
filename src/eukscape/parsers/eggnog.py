"""eggNOG-mapper .emapper.annotations: version detected from the header row, only the needed columns read.
2.1.2 and later are supported; earlier layouts, empty and truncated files are rejected with what to do."""

import gzip
import os
import re
from collections import deque
from pathlib import Path

import polars as pl

from eukscape.errors import InputError

## === START: Columns === ##
# Our name -> the 2.1.2+ header name.
COLUMNS = {"protein_id": "#query", "cog": "COG_category", "ko": "KEGG_ko", "name": "Preferred_name"}
V1_MARKERS = ("KEGG_KOs", "COG cat")
# 2.0.x writes "#query_name"; 2.0.x and 2.1.0-2.1.1 give COG letters as best_og_cat / best_OG_cat, not COG_category.
PRE_212_MARKERS = ("#query_name", "best_og_cat", "best_OG_cat", "narr_og_cat", "narr_OG_cat")
# Written last when comments are on (annotation/output.py, output_annotations_footer); a killed job lacks it.
FOOTER = re.compile(r"^## \d+ queries scanned")
## === END: Columns === ##


## === START: Detection === ##
def _open(path: Path):
    """Text handle on a plain or gzipped file."""
    return gzip.open(path, "rt") if str(path).endswith(".gz") else open(path)


def header(path: Path) -> list[str]:
    """Column names: the first line starting "#query", or the first line that is not a comment (no header)."""
    with _open(path) as handle:
        for line in handle:
            if line.startswith("#query"):
                return line.rstrip("\r\n").split("\t")
            if not line.startswith("#"):
                return line.rstrip("\r\n").split("\t")
    return []


def _ends(path: Path, n: int = 5) -> tuple[str, list[str]]:
    """(first line, last n non-empty lines) of the file."""
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rb") as handle:
        first = handle.readline()
        if not str(path).endswith(".gz"):
            # A plain file: only its tail is read, so validate stays fast on large files.
            handle.seek(max(handle.tell(), os.path.getsize(path) - 8192))
        last = deque((line for line in handle if line.strip()), maxlen=n)
    return (first.decode(errors="replace"),
            [line.decode(errors="replace").rstrip("\r\n") for line in last])


def detect(path: Path) -> tuple[str, dict[str, str]]:
    """(version label, our name -> the file's column name); raises InputError for unusable files."""
    if os.path.getsize(path) == 0:
        raise InputError(f"{path}: empty file (0 bytes), as a killed eggNOG-mapper job leaves; rerun it, or leave "
                         "the eggnog cell blank if eggNOG-mapper was not run for this sample")
    columns = header(path)
    if not columns or not columns[0].startswith("#"):
        raise InputError(f"{path}: no header row starting '#query'; is this an eggNOG-mapper .emapper.annotations "
                         "file?")
    if any(m in columns for m in V1_MARKERS):
        raise InputError(f"{path}: eggNOG-mapper 1.x layout is not supported; re-annotate with 2.1.2 or later")
    if any(m in columns for m in PRE_212_MARKERS):
        raise InputError(f"{path}: eggNOG-mapper before 2.1.2 is not supported (no COG_category column); "
                         "re-annotate with 2.1.2 or later")
    missing = [name for name in COLUMNS.values() if name not in columns]
    if missing:
        raise InputError(f"{path}: no column(s) {', '.join(missing)} in the header row")
    first, last = _ends(path)
    if not first.startswith("##"):
        # Run with --no_file_comments: no footer, so a cut-off file cannot be told from a complete one.
        return "2.1 (no comment lines)", dict(COLUMNS)
    if not any(FOOTER.match(line) for line in last):
        raise InputError(f"{path}: no '## N queries scanned' line at the end, so the file is incomplete (a killed "
                         "or still-running eggNOG-mapper job); rerun it")
    return "2.1", dict(COLUMNS)
## === END: Detection === ##


## === START: Reading === ##
def read(path: Path) -> tuple[pl.DataFrame, str]:
    """(protein_id, cog, ko, name as strings, version label)."""
    version, mapping = detect(path)
    # quote_char=None: descriptions contain stray quotes.
    table = pl.read_csv(path, separator="\t", comment_prefix="##", quote_char=None, infer_schema=False,
                        columns=list(mapping.values()))
    return table.rename({v: k for k, v in mapping.items()}).select(list(COLUMNS)), version
## === END: Reading === ##
