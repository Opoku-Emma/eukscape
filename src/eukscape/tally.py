"""tally: one sample reduced to a long table of exact, mergeable counts (sample_id, protein_group, kind, feature,
value) and a JSON sidecar renamed into place last, so a JSON marks a complete tally."""

import json
import multiprocessing
import os
import zlib
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import polars as pl

from eukscape import __version__
from eukscape.errors import InputError
from eukscape.parsers import dbcan, eggnog, metaeuk
from eukscape.parsers.features import NONE_VALUES, cazy_class, cog_letters, kos
from eukscape.sheet import Sample

## === START: Schema and settings === ##
ALL = "(all)"
NO_GROUP = "(none)"
SCHEMA = {"sample_id": pl.String, "protein_group": pl.String, "kind": pl.String, "feature": pl.String,
          "value": pl.Int64}
PAIRS = {"protein_id": pl.String, "feature": pl.String}


@dataclass(frozen=True)
class TallyConfig:
    """Settings that change the counts; merge refuses tallies made with different ones."""

    length_edges: tuple[int, ...] = (100, 300, 1000)
    exon_edges: tuple[int, ...] = (2, 4, 10)
    dbcan_min_tools: int = 2

    def as_dict(self) -> dict:
        """JSON-ready form, also used for equality across tallies."""
        return {"length_edges": list(self.length_edges), "exon_edges": list(self.exon_edges),
                "dbcan_min_tools": self.dbcan_min_tools}


def bin_labels(edges: tuple[int, ...], minimum: int = 1) -> list[str]:
    """Labels of the bins [minimum, e0), [e0, e1), ..., [en, inf): (2, 4, 10) -> 1, 2-3, 4-9, >=10."""
    if list(edges) != sorted(set(edges)) or edges[0] <= minimum:
        raise InputError(f"bin edges {edges} must be increasing, distinct and above {minimum}")
    labels = [str(minimum) if edges[0] - minimum == 1 else f"<{edges[0]}"]
    labels += [str(lo) if hi - lo == 1 else f"{lo}-{hi - 1}" for lo, hi in zip(edges, edges[1:])]
    return labels + [f">={edges[-1]}"]


def bin_expr(column: str, edges: tuple[int, ...]) -> pl.Expr:
    """Bin label of a non-null integer column."""
    labels = bin_labels(edges)
    expr = pl.lit(labels[-1])
    # Built from the top edge down, so the outermost test is the lowest edge.
    for edge, label in reversed(list(zip(edges, labels))):
        expr = pl.when(pl.col(column) < edge).then(pl.lit(label)).otherwise(expr)
    return expr
## === END: Schema and settings === ##


## === START: Inputs === ##
def _pairs(pairs: list[tuple[str, str]]) -> pl.DataFrame:
    """(protein_id, feature) rows, each pair once."""
    if not pairs:
        return pl.DataFrame(schema=PAIRS)
    return pl.DataFrame(pairs, schema=PAIRS, orient="row").unique()


def _check_ids(found: pl.Series, proteins: pl.DataFrame, path: Path, fasta: Path) -> None:
    """Stop when a file names proteins that are not in the sample's FASTA: it was paired with the wrong sample."""
    unknown = pl.DataFrame({"protein_id": found}).join(proteins.select("protein_id"), on="protein_id", how="anti")
    if unknown.height:
        raise InputError(f"{path}: {unknown.height:,} protein ID(s) not in {fasta}, e.g. {unknown['protein_id'][0]}; "
                         "was it made from a different FASTA?")


def _groups(sample: Sample, groups_path: Path | None, proteins: pl.DataFrame) -> pl.DataFrame | None:
    """protein_id -> protein_group for every protein ((none) when unlisted), or None without a groups table."""
    if sample.protein_groups is not None:
        source = sample.protein_groups
        table = pl.read_csv(source, separator="\t", infer_schema=False)
    elif groups_path is not None:
        source = groups_path
        if "sample_id" not in pl.read_csv(source, separator="\t", n_rows=0).columns:
            raise InputError(f"{source}: needs columns sample_id, protein_id and group")
        table = (pl.scan_csv(source, separator="\t", infer_schema=False)
                 .filter(pl.col("sample_id") == sample.sample_id).collect())
    else:
        return None
    if not {"protein_id", "group"} <= set(table.columns):
        raise InputError(f"{source}: needs columns protein_id and group")
    table = table.select("protein_id", pl.col("group").alias("protein_group"))
    if table["protein_id"].is_duplicated().any():
        raise InputError(f"{source}: a protein has more than one group in sample {sample.sample_id}")
    if table["protein_group"].is_in([ALL, NO_GROUP]).any():
        raise InputError(f"{source}: group names {ALL} and {NO_GROUP} are reserved")
    _check_ids(table["protein_id"], proteins, source, sample.metaeuk_fasta)
    return (proteins.select("protein_id").join(table, on="protein_id", how="left")
            .with_columns(pl.col("protein_group").fill_null(NO_GROUP)))


def _restore_dbcan_ids(families: pl.DataFrame, proteins: pl.DataFrame, sample: Sample) -> tuple[pl.DataFrame, int]:
    """(families with run_dbcan 5's cut IDs mapped back to FASTA IDs, how many distinct IDs were changed)."""
    if families.height == 0:
        return families, 0
    mapping = dbcan.id_map(proteins["protein_id"])
    exact = set(proteins["protein_id"])
    found = families["protein_id"].unique().to_list()
    # run_dbcan 5.0-5.1 have no ID cleaning and write full IDs: an ID the cut rule cannot place is tried as is.
    for p in found:
        if mapping.get(p) is None and p in exact:
            mapping[p] = p
    unknown = [p for p in found if mapping.get(p) is None]
    if unknown:
        raise InputError(f"{sample.dbcan}: {len(unknown):,} Gene ID(s) match no protein in {sample.metaeuk_fasta}, "
                         f"even allowing for run_dbcan 5's 80-character ID cut, e.g. {unknown[0]}; "
                         "was it made from a different FASTA?")
    restore = {p: mapping[p] for p in found}
    restored = families.with_columns(pl.col("protein_id").replace_strict(restore, return_dtype=pl.String))
    return restored, sum(1 for cut, full in restore.items() if cut != full)


def _flag(proteins: pl.DataFrame, hits: pl.DataFrame, name: str) -> pl.DataFrame:
    """Add a boolean column: the protein appears in hits."""
    marked = hits.select("protein_id").unique().with_columns(pl.lit(True).alias(name))
    return proteins.join(marked, on="protein_id", how="left").with_columns(pl.col(name).fill_null(False))
## === END: Inputs === ##


## === START: Counting === ##
def _count(pairs: pl.DataFrame, kind: str, groups: pl.DataFrame | None) -> pl.DataFrame:
    """Proteins per feature (each protein once per feature), for all proteins and per protein group."""
    pairs = pairs.select("protein_id", "feature").unique()
    frames = [pairs.group_by("feature").agg(pl.len().alias("value")).with_columns(pl.lit(ALL).alias("protein_group"))]
    if groups is not None:
        frames.append(pairs.join(groups, on="protein_id", how="inner")
                      .group_by("protein_group", "feature").agg(pl.len().alias("value")))
    return pl.concat([f.select("protein_group", pl.lit(kind).alias("kind"), "feature", pl.col("value").cast(pl.Int64))
                      for f in frames])


def _stats(proteins: pl.DataFrame, flags: list[str], grouped: bool) -> pl.DataFrame:
    """stat rows per protein group: counts, flags, length and exon sum / min / max; null results dropped."""
    aggs = [pl.len().alias("proteins"), *[pl.col(f).sum().alias(f) for f in flags],
            pl.col("length").sum().alias("length_sum"), pl.col("length").min().alias("length_min"),
            pl.col("length").max().alias("length_max"), pl.col("exons").count().alias("exons_counted"),
            pl.col("exons").sum().alias("exons_sum"), pl.col("exons").min().alias("exons_min"),
            pl.col("exons").max().alias("exons_max")]
    frames = [proteins.select(aggs).with_columns(pl.lit(ALL).alias("protein_group"))]
    if grouped:
        frames.append(proteins.group_by("protein_group").agg(aggs))
    long = [f.select("protein_group", *[pl.col(a.meta.output_name()).cast(pl.Int64) for a in aggs])
            .unpivot(index="protein_group", variable_name="feature", value_name="value") for f in frames]
    return pl.concat(long).drop_nulls("value").select("protein_group", pl.lit("stat").alias("kind"), "feature",
                                                      "value")


def tally_sample(sample: Sample, config: TallyConfig, groups_path: Path | None = None) -> tuple[pl.DataFrame, dict]:
    """(the sample's tally table, its JSON info)."""
    proteins = metaeuk.read_proteins(sample.metaeuk_fasta)
    if proteins.height == 0:
        # Empty is what a killed MetaEuk job leaves; counting it as 0 proteins would add it to every denominator.
        raise InputError(f"{sample.metaeuk_fasta}: no proteins; rerun MetaEuk, or leave the sample out of the sheet "
                         "if it truly has no predictions")
    info = {"sample_id": sample.sample_id, "eukscape": __version__, "config": config.as_dict(),
            "inputs": fingerprints(sample, groups_path), "formats": {}, "proteins": proteins.height,
            "proteins_without_exons": int(proteins["exons"].null_count())}
    groups = _groups(sample, groups_path, proteins)
    if groups is not None:
        proteins = proteins.join(groups, on="protein_id", how="left")
    flags, parts = [], []

    if sample.eggnog is not None:
        table, info["formats"]["eggnog"] = eggnog.read(sample.eggnog)
        _check_ids(table["protein_id"], proteins, sample.eggnog, sample.metaeuk_fasta)
        rows = list(zip(table["protein_id"], table["cog"], table["ko"], table["name"]))
        cog = _pairs([(p, c) for p, value, _, _ in rows for c in cog_letters(value)])
        ko = _pairs([(p, k) for p, _, value, _ in rows for k in kos(value)])
        names = _pairs([(p, f"{k}:{name}") for p, _, value, name in rows
                        if name is not None and name not in NONE_VALUES for k in kos(value)])
        for name, hits in (("with_eggnog", table), ("with_cog", cog), ("with_ko", ko)):
            proteins = _flag(proteins, hits, name)
            flags.append(name)
        parts += [_count(cog, "cog", groups), _count(ko, "ko", groups), _count(names, "ko_name", None)]
        info["eggnog_proteins"] = table["protein_id"].n_unique()

    if sample.dbcan is not None:
        families, info["formats"]["dbcan"] = dbcan.read(sample.dbcan, config.dbcan_min_tools)
        if info["formats"]["dbcan"] == "5":
            families, info["dbcan_ids_restored"] = _restore_dbcan_ids(families, proteins, sample)
        else:
            _check_ids(families["protein_id"], proteins, sample.dbcan, sample.metaeuk_fasta)
        families = families.rename({"family": "feature"})
        classes = families.with_columns(pl.col("feature").map_elements(cazy_class, return_dtype=pl.String))
        proteins = _flag(proteins, families, "with_cazy")
        flags.append("with_cazy")
        parts += [_count(families, "cazy_family", groups), _count(classes, "cazy_class", groups)]

    parts.append(_stats(proteins, flags, groups is not None))
    parts.append(_count(proteins.select("protein_id", bin_expr("length", config.length_edges).alias("feature")),
                        "length_bin", groups))
    with_exons = proteins.filter(pl.col("exons").is_not_null())
    parts.append(_count(with_exons.select("protein_id", bin_expr("exons", config.exon_edges).alias("feature")),
                        "exon_bin", groups))
    input_bp = sample.input_bp if sample.input_bp is not None else (
        metaeuk.fasta_bp(sample.contigs) if sample.contigs is not None else None)
    if input_bp is not None:
        parts.append(pl.DataFrame({"protein_group": [ALL], "kind": ["stat"], "feature": ["input_bp"],
                                   "value": [input_bp]}, schema={k: SCHEMA[k] for k in SCHEMA if k != "sample_id"}))

    tally = (pl.concat(parts).with_columns(pl.lit(sample.sample_id).alias("sample_id")).select(list(SCHEMA))
             .sort("protein_group", "kind", "feature"))
    return tally, info
## === END: Counting === ##


## === START: Files === ##
# Errors from reading a damaged file (truncated gzip, bad bytes, a malformed table), reported per sample.
READ_ERRORS = (OSError, EOFError, UnicodeDecodeError, zlib.error, pl.exceptions.PolarsError)


def fingerprints(sample: Sample, groups_path: Path | None) -> dict:
    """Path, size and mtime of every input, and input_bp: a tally is current while these are unchanged."""
    files = sample.inputs() | ({"global_protein_groups": groups_path} if groups_path is not None else {})
    out = {name: {"path": str(p), "size": p.stat().st_size, "mtime_ns": p.stat().st_mtime_ns}
           for name, p in files.items()}
    out["input_bp"] = sample.input_bp
    return out


def paths(out_dir: Path, sample_id: str) -> tuple[Path, Path]:
    """(tally parquet, tally JSON) of a sample."""
    return out_dir / f"{sample_id}.parquet", out_dir / f"{sample_id}.json"


def is_current(sample: Sample, out_dir: Path, config: TallyConfig, groups_path: Path | None) -> bool:
    """A complete tally exists and was made from the same inputs and settings."""
    table, meta = paths(out_dir, sample.sample_id)
    if not (table.is_file() and meta.is_file()):
        return False
    info = json.loads(meta.read_text())
    # A new EukScape version may count differently, so its tallies are redone.
    return (info.get("eukscape") == __version__ and info.get("config") == config.as_dict()
            and info.get("inputs") == fingerprints(sample, groups_path))


def write(out_dir: Path, tally: pl.DataFrame, info: dict) -> None:
    """Parquet then JSON, each via .tmp and rename; the JSON last marks completion."""
    table, meta = paths(out_dir, info["sample_id"])
    meta.unlink(missing_ok=True)
    tally.write_parquet(f"{table}.tmp")
    os.replace(f"{table}.tmp", table)
    Path(f"{meta}.tmp").write_text(json.dumps(info, indent=1) + "\n")
    os.replace(f"{meta}.tmp", meta)


def tally_one(sample: Sample, out_dir: Path, config: TallyConfig, groups_path: Path | None,
              force: bool) -> tuple[str, str]:
    """(sample_id, outcome message) for one sample; input errors are returned, not raised, so the rest go on."""
    if not force and is_current(sample, out_dir, config, groups_path):
        return sample.sample_id, "skipped (up to date)"
    # Remove the old tally first: if this attempt fails, merge must see the sample as missing, not reuse stale counts.
    paths(out_dir, sample.sample_id)[1].unlink(missing_ok=True)
    try:
        tally, info = tally_sample(sample, config, groups_path)
    except InputError as error:
        return sample.sample_id, f"FAILED: {error}"
    except READ_ERRORS as error:
        # A truncated .gz or a mangled table: this sample fails, the rest of the block goes on.
        return sample.sample_id, f"FAILED: an input could not be read ({type(error).__name__}: {error})"
    write(out_dir, tally, info)
    return sample.sample_id, f"{info['proteins']:,} proteins, {tally.height:,} rows"


def run_tally(samples: list[Sample], out_dir: Path, config: TallyConfig, groups_path: Path | None = None,
              force: bool = False, jobs: int = 1) -> list[str]:
    """Tally every sample (in `jobs` processes); returns the IDs that failed."""
    out_dir.mkdir(parents=True, exist_ok=True)
    if not samples:
        return []
    args = [(s, out_dir, config, groups_path, force) for s in samples]
    if jobs > 1:
        # spawn, not fork: forking after polars has started its thread pool can deadlock.
        with ProcessPoolExecutor(max_workers=jobs, mp_context=multiprocessing.get_context("spawn")) as pool:
            results = pool.map(tally_one, *zip(*args))
            outcomes = list(_report(results))
    else:
        outcomes = list(_report(tally_one(*a) for a in args))
    return [sid for sid, message in outcomes if message.startswith("FAILED")]


def _report(results):
    """Print each outcome as it arrives and pass it on."""
    for sample_id, message in results:
        print(f"[{sample_id}] {message}", flush=True)
        yield sample_id, message
## === END: Files === ##
