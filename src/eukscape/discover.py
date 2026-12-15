"""Build a sample sheet from a metadata TSV and the folders holding MetaEuk, eggNOG-mapper and run_dbcan output.
File names pick candidates and tie them to samples; the first lines of each candidate confirm what it is."""

import csv
import gzip
import os
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from eukscape.errors import InputError
from eukscape.parsers import dbcan, eggnog, metaeuk
from eukscape.sheet import KNOWN_COLUMNS, PATH_COLUMNS, SAMPLE_ID

## === START: Rules === ##
# Columns this command can search for, in sheet order.
SEARCHED = ("metaeuk_fasta", "eggnog", "dbcan", "contigs")
OPTION = {"metaeuk_fasta": "metaeuk", "eggnog": "eggnog", "dbcan": "dbcan", "contigs": "contigs"}
# A file name belongs to sample X when it starts with X and one of these; S1 never takes S10's files.
SEPARATORS = "._-"
PROTEIN_SUFFIXES = (".fas", ".fasta", ".fa", ".faa")
NUCLEOTIDE_SUFFIXES = (".fasta", ".fa", ".fna", ".fas", ".fsa")
# run_dbcan's copy of its protein input sits next to overview.tsv; it is not MetaEuk output.
NOT_METAEUK = ("uniInput", "uniInput.faa")
# Enough sequence to tell protein from DNA without reading a whole contig file.
HEAD_BYTES = 65536
NUCLEOTIDE_SHARE = 0.9
MAX_LISTED = 10


def strip_gz(name: str) -> str:
    """File name without a trailing .gz."""
    return name[:-3] if name.endswith(".gz") else name


def name_matches(column: str, name: str) -> bool:
    """Whether a file name makes the file a candidate for this column (content decides later)."""
    base = strip_gz(name)
    if column == "metaeuk_fasta":
        return base.endswith(PROTEIN_SUFFIXES) and base not in NOT_METAEUK
    if column == "contigs":
        return base.endswith(NUCLEOTIDE_SUFFIXES)
    if column == "eggnog":
        return base.endswith(".emapper.annotations")
    if column == "dbcan":
        return any(base == f or base.endswith(sep + f) for f in ("overview.tsv", "overview.txt")
                   for sep in ("", *SEPARATORS))
    raise ValueError(column)


def skipped_folder(name: str) -> bool:
    """Folders a resumable pipeline leaves half-written, and hidden folders (.git, .snakemake, .pixi)."""
    return name.endswith(".inprogress") or ".failed_" in name or name.startswith(".")
## === END: Rules === ##


## === START: Metadata === ##
@dataclass
class Metadata:
    """The user's metadata TSV: columns in order and one dict per row, sample IDs checked."""

    path: Path
    columns: list[str]
    rows: list[dict[str, str]]

    @property
    def ids(self) -> list[str]:
        """Sample IDs in file order."""
        return [row["sample_id"] for row in self.rows]


def read_metadata(path: Path) -> Metadata:
    """The metadata TSV; raises InputError listing every bad or duplicate sample_id."""
    path = Path(path)
    if not path.is_file():
        raise InputError(f"{path}: metadata file not found")
    try:
        with open(path, newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle, delimiter="\t")
            columns = list(reader.fieldnames or [])
            rows = [{c: (row.get(c) or "").strip() for c in columns} for row in reader]
    except UnicodeDecodeError:
        raise InputError(f"{path}: not UTF-8 text; save it as UTF-8 (in Excel: \"UTF-8 tab-delimited\")") from None
    if "sample_id" not in columns:
        raise InputError(f"{path}: no sample_id column (the first line must be a tab-separated header)")
    problems, seen = [], set()
    for line, row in enumerate(rows, start=2):
        sample_id = row["sample_id"]
        if not SAMPLE_ID.match(sample_id):
            problems.append(f"{path}:{line}: sample_id {sample_id!r} is empty or has characters outside "
                            "A-Z a-z 0-9 . _ -")
        elif sample_id in seen:
            problems.append(f"{path}:{line}: duplicate sample_id {sample_id}")
        seen.add(sample_id)
    if problems:
        raise InputError(f"{len(problems)} problem(s) in the metadata:\n  " + "\n  ".join(problems))
    if not rows:
        raise InputError(f"{path}: no samples")
    return Metadata(path, columns, rows)
## === END: Metadata === ##


## === START: Scan === ##
def walk(root: Path, wanted) -> list[tuple[str, ...]]:
    """Path parts (relative to root) of every file whose name passes `wanted`, in one recursive scandir pass."""
    found, seen, stack = [], set(), [(str(root), ())]
    while stack:
        folder, parts = stack.pop()
        try:
            info = os.stat(folder)
            # Symlinked folders are followed once; the (device, inode) set stops loops.
            if (info.st_dev, info.st_ino) in seen:
                continue
            seen.add((info.st_dev, info.st_ino))
            entries = list(os.scandir(folder))
        except OSError:
            continue
        for entry in entries:
            try:
                if entry.is_dir():
                    if not skipped_folder(entry.name):
                        stack.append((entry.path, (*parts, entry.name)))
                elif entry.is_file() and wanted(entry.name):
                    found.append((*parts, entry.name))
            except OSError:
                continue
    return sorted(found)


def owners(parts: tuple[str, ...], ids: set[str]) -> set[str]:
    """Samples a file could belong to: a folder named exactly X, else the longest X that starts the file name."""
    by_folder = {p for p in parts[:-1] if p in ids}
    name = parts[-1]
    prefixes = [name[:i] for i, c in enumerate(name) if c in SEPARATORS and name[:i] in ids]
    by_name = max(prefixes, key=len) if prefixes else None
    if by_folder:
        # A file named after another sample inside a sample's folder cannot be placed.
        return by_folder | ({by_name} if by_name else set())
    return {by_name} if by_name else set()
## === END: Scan === ##


## === START: Content === ##
def fasta_head(path: Path) -> tuple[str, str]:
    """(kind, first header) from the first 64 kB: kind is protein, nucleotide, empty or not FASTA."""
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt") as handle:
        text = handle.read(HEAD_BYTES)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return "empty", ""
    if not lines[0].startswith(">"):
        return "not FASTA", ""
    sequence = []
    for line in lines[1:]:
        if line.startswith(">"):
            break
        sequence.append(line)
    residues = "".join(sequence).upper().rstrip("*")
    if not residues:
        return "empty", lines[0][1:]
    dna = sum(residues.count(base) for base in "ACGTUN")
    return ("nucleotide" if dna >= NUCLEOTIDE_SHARE * len(residues) else "protein"), lines[0][1:]


def confirm(column: str, path: Path) -> tuple[str, str]:
    """("ok" | "empty" | "rejected", reason) from the file's first lines."""
    try:
        if column in ("metaeuk_fasta", "contigs"):
            kind, first = fasta_head(path)
            if kind == "empty":
                return "empty", "no sequence"
            if column == "metaeuk_fasta":
                return ("ok", "") if kind == "protein" else ("rejected", kind)
            if kind != "nucleotide":
                return "rejected", kind
            # MetaEuk's *.codon.fas is nucleotide too, but its headers are MetaEuk's.
            token = first.split(maxsplit=1)[0] if first.strip() else ""
            if metaeuk.exons_from_header(token) is not None:
                return "rejected", "MetaEuk codon FASTA"
            return "ok", ""
        # Zero-byte and truncated annotation files raise InputError, so they are rejected with the reason.
        if column == "eggnog":
            eggnog.detect(path)
        else:
            dbcan.detect(path)
        return "ok", ""
    except InputError as error:
        return "rejected", str(error).removeprefix(f"{path}: ")
    except (OSError, UnicodeDecodeError, EOFError) as error:
        return "rejected", f"unreadable ({error.__class__.__name__})"
## === END: Content === ##


## === START: Search === ##
@dataclass
class Found:
    """One column's search result: chosen path per sample, plus what could not be placed or decided."""

    paths: dict[str, str] = field(default_factory=dict)
    ambiguous: dict[str, list[str]] = field(default_factory=dict)
    rejected: dict[str, list[str]] = field(default_factory=dict)
    unplaceable: list[str] = field(default_factory=list)


def choose(column: str, candidates: list[str], found: Found, sample: str) -> None:
    """Keep the one candidate whose content confirms it; empty files count only when nothing else does."""
    ok, empty = [], []
    for path in candidates:
        status, reason = confirm(column, Path(path))
        if status == "ok":
            ok.append(path)
        elif status == "empty":
            empty.append(path)
        else:
            found.rejected.setdefault(sample, []).append(f"{path} ({reason})")
    chosen = ok or empty
    if len(chosen) == 1:
        found.paths[sample] = chosen[0]
    elif chosen:
        found.ambiguous[sample] = chosen


def search_pattern(column: str, root: Path, pattern: str, ids: list[str]) -> Found:
    """Each sample's file at root/pattern with {sample} filled in; no scan."""
    found = Found()
    for sample in ids:
        path = os.path.abspath(root / pattern.replace("{sample}", sample))
        if os.path.isfile(path):
            choose(column, [path], found, sample)
    return found


def search_tree(column: str, root: Path, files: list[tuple[str, ...]], ids: list[str]) -> Found:
    """Candidates for one column among the scanned files, placed by sample and confirmed by content."""
    found, id_set, by_sample = Found(), set(ids), defaultdict(list)
    base = os.path.abspath(root)
    for parts in files:
        if not name_matches(column, parts[-1]):
            continue
        samples = owners(parts, id_set)
        path = os.path.join(base, *parts)
        if len(samples) == 1:
            by_sample[next(iter(samples))].append(path)
        elif samples:
            found.unplaceable.append(f"{path} (could be {', '.join(sorted(samples))})")
    for sample in ids:
        if by_sample[sample]:
            choose(column, by_sample[sample], found, sample)
    return found
## === END: Search === ##


## === START: Build === ##
def listing(items: list[str]) -> str:
    """Up to MAX_LISTED items, one per line, and how many more."""
    text = "\n  ".join(items[:MAX_LISTED])
    return text + (f"\n  ... and {len(items) - MAX_LISTED} more" if len(items) > MAX_LISTED else "")


def check_problems(found: dict[str, Found], ids: list[str]) -> None:
    """InputError for unplaceable files, samples with several candidates and samples without MetaEuk output."""
    problems = []
    for column, result in found.items():
        option = OPTION[column]
        if result.unplaceable:
            problems.append(f"{column}: {len(result.unplaceable)} file(s) match more than one sample; pass "
                            f"--{option}-pattern:\n  " + listing(result.unplaceable))
        if result.ambiguous:
            lines = [f"{s}: " + ", ".join(paths) for s, paths in result.ambiguous.items()]
            problems.append(f"{column}: {len(lines)} sample(s) have several candidate files; pass "
                            f"--{option}-pattern, e.g. '{{sample}}/proteins.fas':\n  " + listing(lines))
    metaeuk_found = found.get("metaeuk_fasta")
    if metaeuk_found is not None:
        missing = [s for s in ids if s not in metaeuk_found.paths and s not in metaeuk_found.ambiguous]
        if missing:
            lines = [s + ("; rejected " + ", ".join(metaeuk_found.rejected[s]) if s in metaeuk_found.rejected
                          else "") for s in missing]
            problems.append(f"metaeuk_fasta: no MetaEuk protein FASTA found for {len(missing)} sample(s); check "
                            "--metaeuk or pass --metaeuk-pattern:\n  " + listing(lines))
    if problems:
        raise InputError("\n".join(problems))


def absolute(value: str, base: Path) -> str:
    """A user's path cell made absolute against the metadata file's folder; blank stays blank."""
    if not value:
        return ""
    return value if os.path.isabs(value) else os.path.abspath(base / value)


def build_sheet(metadata_path: Path, roots: dict[str, Path | None], patterns: dict[str, str | None],
                out: Path) -> dict:
    """Write the sample sheet to `out`; returns {column: (source, found, not found)} and rejected candidates."""
    meta = read_metadata(metadata_path)
    ids = meta.ids
    for column in SEARCHED:
        option, root, pattern = OPTION[column], roots.get(column), patterns.get(column)
        if pattern is not None and root is None:
            raise InputError(f"--{option}-pattern needs --{option} DIR (the pattern is relative to it)")
        if pattern is not None and "{sample}" not in pattern:
            raise InputError(f"--{option}-pattern {pattern!r}: must contain {{sample}}")
        if root is not None and not Path(root).is_dir():
            raise InputError(f"--{option} {root}: not a directory")
    if roots.get("metaeuk_fasta") is None and "metaeuk_fasta" not in meta.columns:
        raise InputError("give --metaeuk DIR (or a metaeuk_fasta column in the metadata)")

    # One scan per distinct folder, shared by every tool that searches it.
    to_search = [c for c in SEARCHED if roots.get(c) is not None and c not in meta.columns]
    scanned_roots = {os.path.abspath(roots[c]) for c in to_search if patterns.get(c) is None}
    columns_by_root = {r: [c for c in to_search if os.path.abspath(roots[c]) == r and patterns.get(c) is None]
                       for r in scanned_roots}
    scans = {r: walk(Path(r), lambda name, cs=tuple(cs): any(name_matches(c, name) for c in cs))
             for r, cs in columns_by_root.items()}
    found = {}
    for column in to_search:
        root, pattern = Path(roots[column]), patterns.get(column)
        if pattern is not None:
            found[column] = search_pattern(column, root, pattern, ids)
        else:
            found[column] = search_tree(column, root, scans[os.path.abspath(root)], ids)
    check_problems(found, ids)

    base = meta.path.parent
    path_columns = [c for c in SEARCHED if c in found or c in meta.columns]
    path_columns += [c for c in PATH_COLUMNS if c not in SEARCHED and c in meta.columns]
    path_columns += [c for c in KNOWN_COLUMNS if c not in path_columns and c != "sample_id" and c in meta.columns]
    rest = [c for c in meta.columns if c != "sample_id" and c not in path_columns]
    header = ["sample_id", *path_columns, *rest]
    lines = ["\t".join(header)]
    for row in meta.rows:
        cells = dict(row)
        for column in path_columns:
            if column in found:
                cells[column] = found[column].paths.get(row["sample_id"], "")
            elif column in PATH_COLUMNS:
                cells[column] = absolute(row[column], base)
        lines.append("\t".join(cells[c] for c in header))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text("\n".join(lines) + "\n")
    os.replace(tmp, out)

    summary = {}
    for column in path_columns:
        if column in found:
            n = len(found[column].paths)
            source = "pattern" if patterns.get(column) else "search"
        elif column in SEARCHED:
            n = sum(1 for row in meta.rows if row[column])
            source = "metadata"
        else:
            continue
        summary[column] = (source, n, len(ids) - n)
    rejected = [f"{s}: {r}" for column, result in found.items() if column != "metaeuk_fasta"
                for s, rs in result.rejected.items() if s not in result.paths for r in rs]
    return {"samples": len(ids), "columns": summary, "rejected": rejected}
## === END: Build === ##
