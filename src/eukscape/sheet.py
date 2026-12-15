"""Sample sheet: one row per sample with its MetaEuk FASTA, optional annotation files and free metadata columns.
Relative paths resolve against the sheet's directory; a blank cell means the sample lacks that input."""

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

from eukscape.errors import InputError

## === START: Columns === ##
PATH_COLUMNS = ("metaeuk_fasta", "eggnog", "dbcan", "gff", "contigs", "protein_groups")
KNOWN_COLUMNS = ("sample_id", *PATH_COLUMNS, "input_bp")
REQUIRED_COLUMNS = ("sample_id", "metaeuk_fasta")
# Names EukScape itself writes into samples.tsv or uses as a grouping (merge.SUMMARY_COLUMNS, protein_group): a
# metadata column with one of them would be overwritten, renamed or misread downstream.
RESERVED_COLUMNS = ("protein_group", "proteins", "proteins_per_mb", "pct_eggnog", "pct_cog", "pct_ko", "pct_cazy",
                    "length_min", "length_mean", "length_max", "exons_min", "exons_mean", "exons_max")
# Sample IDs become file names and KEGG-Decoder genome names.
SAMPLE_ID = re.compile(r"^[A-Za-z0-9._-]+$")
## === END: Columns === ##


## === START: Sample === ##
@dataclass(frozen=True)
class Sample:
    """One sheet row: input paths (None when absent), input size and the remaining columns as metadata."""

    sample_id: str
    metaeuk_fasta: Path
    eggnog: Path | None = None
    dbcan: Path | None = None
    gff: Path | None = None
    contigs: Path | None = None
    protein_groups: Path | None = None
    input_bp: int | None = None
    metadata: dict[str, str] = field(default_factory=dict)

    def inputs(self) -> dict[str, Path]:
        """The input files this sample has, by column name."""
        return {name: getattr(self, name) for name in PATH_COLUMNS if getattr(self, name) is not None}
## === END: Sample === ##


## === START: Reading === ##
def read_sheet(path: Path, check_files: bool = True) -> list[Sample]:
    """All rows of the sheet; raises InputError listing every problem found, not just the first."""
    path = Path(path)
    if not path.is_file():
        raise InputError(f"{path}: sample sheet not found")
    try:
        with open(path, newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle, delimiter="\t")
            columns = reader.fieldnames or []
            rows = list(reader)
    except UnicodeDecodeError:
        raise InputError(f"{path}: not UTF-8 text; save it as UTF-8 (in Excel: \"UTF-8 tab-delimited\")") from None
    missing = [c for c in REQUIRED_COLUMNS if c not in columns]
    if missing:
        raise InputError(f"{path}: missing column(s) {', '.join(missing)}")
    metadata_columns = [c for c in columns if c not in KNOWN_COLUMNS]
    reserved = [c for c in metadata_columns if c in RESERVED_COLUMNS]
    if reserved:
        raise InputError(f"{path}: column name(s) {', '.join(reserved)} are used by EukScape's own output; rename "
                         f"them (e.g. {reserved[0]}_meta)")
    problems, samples, seen = [], [], set()
    for line, row in enumerate(rows, start=2):
        sample_id = (row.get("sample_id") or "").strip()
        where = f"{path}:{line}"
        if not SAMPLE_ID.match(sample_id):
            problems.append(f"{where}: sample_id {sample_id!r} is empty or has characters outside A-Z a-z 0-9 . _ -")
            continue
        if sample_id in seen:
            problems.append(f"{where}: duplicate sample_id {sample_id}")
        seen.add(sample_id)
        paths = {}
        for name in PATH_COLUMNS:
            value = (row.get(name) or "").strip()
            if not value:
                paths[name] = None
                continue
            resolved = Path(value) if Path(value).is_absolute() else path.parent / value
            if check_files and not resolved.is_file():
                problems.append(f"{where}: {name} not found: {resolved}")
            paths[name] = resolved
        if paths["metaeuk_fasta"] is None:
            problems.append(f"{where}: metaeuk_fasta is empty")
            continue
        input_bp = (row.get("input_bp") or "").strip()
        if input_bp and not input_bp.isdigit():
            problems.append(f"{where}: input_bp {input_bp!r} is not a whole number")
            input_bp = ""
        samples.append(Sample(sample_id=sample_id, **paths, input_bp=int(input_bp) if input_bp else None,
                              metadata={c: (row.get(c) or "").strip() for c in metadata_columns}))
    if problems:
        raise InputError(f"{len(problems)} problem(s) in the sample sheet:\n  " + "\n  ".join(problems))
    if not samples:
        raise InputError(f"{path}: no samples")
    return samples


def metadata_columns(samples: list[Sample]) -> list[str]:
    """Metadata column names in sheet order."""
    return list(samples[0].metadata) if samples else []


def shard(samples: list[Sample], spec: str) -> list[Sample]:
    """The K-th of N contiguous blocks of rows for `--shard K/N` (K from 1)."""
    try:
        k, n = (int(x) for x in spec.split("/"))
    except ValueError:
        raise InputError(f"--shard {spec!r}: expected K/N, e.g. 3/100") from None
    if not 1 <= k <= n:
        raise InputError(f"--shard {spec!r}: K must be between 1 and N")
    size = -(-len(samples) // n)
    return samples[(k - 1) * size: k * size]
## === END: Reading === ##
