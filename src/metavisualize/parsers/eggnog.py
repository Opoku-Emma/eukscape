"""eggNOG-mapper .emapper.annotations: version detected from the header row, only the needed columns read.
2.1.x is the tested layout; 2.0.x is read through column aliases; 1.x and header-less files are rejected."""

import gzip
from pathlib import Path

import polars as pl

from metavisualize.errors import InputError

## === START: Columns === ##
# Our name -> header names by version, newest first.
ALIASES = {
    "protein_id": ("#query", "#query_name"),
    "cog": ("COG_category", "COG Functional cat."),
    "ko": ("KEGG_ko",),
    "name": ("Preferred_name",),
}
V1_MARKERS = ("KEGG_KOs", "COG cat")
## === END: Columns === ##


## === START: Detection === ##
def header(path: Path) -> list[str]:
    """Column names: the first line that is not a "##" comment."""
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt") as handle:
        for line in handle:
            if not line.startswith("##"):
                return line.rstrip("\n").split("\t")
    return []


def detect(path: Path) -> tuple[str, dict[str, str]]:
    """(version label, our name -> the file's column name); raises InputError for unsupported layouts."""
    columns = header(path)
    if not columns:
        return "empty", {}
    if not columns[0].startswith("#"):
        raise InputError(f"{path}: no header row (eggNOG-mapper --no_file_comments?); rerun without that option")
    if any(m in columns for m in V1_MARKERS):
        raise InputError(f"{path}: eggNOG-mapper 1.x layout is not supported; use 2.1 or later")
    mapping = {}
    for ours, names in ALIASES.items():
        found = next((n for n in names if n in columns), None)
        if found is None:
            raise InputError(f"{path}: no column for {ours} (looked for {', '.join(names)})")
        mapping[ours] = found
    return ("2.1" if mapping["protein_id"] == "#query" else "2.0"), mapping
## === END: Detection === ##


## === START: Reading === ##
def read(path: Path) -> tuple[pl.DataFrame, str]:
    """(protein_id, cog, ko, name as strings, version label)."""
    version, mapping = detect(path)
    if version == "empty":
        return pl.DataFrame(schema={k: pl.String for k in ALIASES}), version
    # quote_char=None: descriptions contain stray quotes.
    table = pl.read_csv(path, separator="\t", comment_prefix="##", quote_char=None, infer_schema=False,
                        columns=list(mapping.values()))
    return table.rename({v: k for k, v in mapping.items()}).select(list(ALIASES)), version
## === END: Reading === ##
