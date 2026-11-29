"""merge: stack the per-sample tallies into tally_long.parquet, a per-sample summary, sample x feature matrices, KO
names and a KEGG-Decoder input. Values combine exactly: stat *_min by min, *_max by max, everything else by sum."""

import json
from collections import Counter
from pathlib import Path

import polars as pl

from eukscape.errors import InputError
from eukscape.sheet import Sample, metadata_columns
from eukscape.tally import ALL, bin_labels, paths

## === START: Settings === ##
MATRIX_KINDS = ("cog", "ko", "cazy_family", "cazy_class", "length_bin", "exon_bin")
# The stat row whose presence shows a sample had the input behind a kind (no row: input not given, not zero).
REQUIRES = {"cog": "with_eggnog", "ko": "with_eggnog", "cazy_family": "with_cazy", "cazy_class": "with_cazy",
            "length_bin": "proteins", "exon_bin": "exons_counted"}
SUMMARY_COLUMNS = ["proteins", "input_bp", "proteins_per_mb", "pct_eggnog", "pct_cog", "pct_ko", "pct_cazy",
                   "length_min", "length_mean", "length_max", "exons_min", "exons_mean", "exons_max"]
STAT_FEATURES = ["proteins", "with_eggnog", "with_cog", "with_ko", "with_cazy", "length_sum", "length_min",
                 "length_max", "exons_counted", "exons_sum", "exons_min", "exons_max", "input_bp"]
## === END: Settings === ##


## === START: Combining === ##
def combine(long: pl.DataFrame, by: tuple[str, ...] = ("protein_group", "kind", "feature")) -> pl.DataFrame:
    """Rows pooled over everything not in `by` (by must include kind and feature), each by its merge rule."""
    if not {"kind", "feature"} <= set(by):
        raise ValueError("combine: `by` must include kind and feature")
    pooled = long.group_by(list(by)).agg(pl.col("value").sum().alias("_sum"), pl.col("value").min().alias("_min"),
                                         pl.col("value").max().alias("_max"))
    is_stat = pl.col("kind") == "stat"
    value = (pl.when(is_stat & pl.col("feature").str.ends_with("_min")).then(pl.col("_min"))
             .when(is_stat & pl.col("feature").str.ends_with("_max")).then(pl.col("_max"))
             .otherwise(pl.col("_sum")))
    return pooled.with_columns(value.alias("value")).drop("_sum", "_min", "_max").sort(list(by))
## === END: Combining === ##


## === START: Loading === ##
def load_tallies(samples: list[Sample], tally_dir: Path,
                 allow_missing: bool) -> tuple[pl.DataFrame, list[dict], list[str]]:
    """(all tallies stacked, their JSON infos, sample IDs without a complete tally)."""
    infos, tables, missing = [], [], []
    for sample in samples:
        table, meta = paths(tally_dir, sample.sample_id)
        if not (table.is_file() and meta.is_file()):
            missing.append(sample.sample_id)
            continue
        infos.append(json.loads(meta.read_text()))
        tables.append(table)
    if missing and not allow_missing:
        shown = ", ".join(missing[:10]) + (" ..." if len(missing) > 10 else "")
        raise InputError(f"{len(missing):,} sample(s) have no complete tally in {tally_dir}: {shown} "
                         "(run tally for them, or pass --allow-missing)")
    if not tables:
        raise InputError(f"no tallies found in {tally_dir}")
    versions = sorted({i.get("eukscape", "?") for i in infos})
    if len(versions) > 1:
        raise InputError(f"tallies in {tally_dir} were made by different EukScape versions ({', '.join(versions)}), "
                         "which may count differently; re-run tally (finished samples of the current version are "
                         "kept)")
    configs = {json.dumps(i["config"], sort_keys=True) for i in infos}
    if len(configs) > 1:
        raise InputError(f"tallies in {tally_dir} were made with different settings: {sorted(configs)}; "
                         "re-run tally with --force and one set of options")
    return pl.scan_parquet(tables).collect(), infos, missing
## === END: Loading === ##


## === START: Outputs === ##
def _available(long: pl.DataFrame, kind: str) -> pl.DataFrame:
    """sample_id of the samples that had the input behind `kind`."""
    marker = REQUIRES[kind]
    rows = long.filter((pl.col("protein_group") == ALL) & (pl.col("kind") == "stat") & (pl.col("feature") == marker))
    if marker == "exons_counted":
        rows = rows.filter(pl.col("value") > 0)
    return rows.select("sample_id")


def sample_summary(long: pl.DataFrame, samples: list[Sample]) -> pl.DataFrame:
    """One row per merged sample: metadata, then proteins, yield, annotation shares and length / exon summaries."""
    stats = (long.filter((pl.col("protein_group") == ALL) & (pl.col("kind") == "stat"))
             .pivot(on="feature", index="sample_id", values="value"))
    stats = stats.with_columns([pl.lit(None, pl.Int64).alias(f) for f in STAT_FEATURES if f not in stats.columns])
    # Null denominators where the count is 0, so empty samples give null rather than NaN or inf.
    proteins = pl.when(pl.col("proteins") > 0).then(pl.col("proteins"))
    with_exons = pl.when(pl.col("exons_counted") > 0).then(pl.col("exons_counted"))
    input_mb = pl.when(pl.col("input_bp") > 0).then(pl.col("input_bp") / 1e6)
    pct = {f"pct_{name}": (100 * pl.col(f"with_{name}") / proteins).round(2)
           for name in ("eggnog", "cog", "ko", "cazy")}
    stats = stats.with_columns(
        **pct,
        proteins_per_mb=(pl.col("proteins") / input_mb).round(2),
        length_mean=(pl.col("length_sum") / proteins).round(1),
        exons_mean=(pl.col("exons_sum") / with_exons).round(3),
    )
    meta_columns = metadata_columns(samples)
    meta = pl.DataFrame({"_order": range(len(samples)), "sample_id": [s.sample_id for s in samples],
                         # Blank cells become null, so they are written empty rather than as "".
                         **{c: pl.Series(c, [s.metadata[c] or None for s in samples], dtype=pl.String)
                            for c in meta_columns}})
    return (meta.join(stats.select("sample_id", *SUMMARY_COLUMNS), on="sample_id", how="inner")
            .sort("_order").drop("_order"))


def matrix(long: pl.DataFrame, kind: str, order: list[str],
           features: list[str] | None = None) -> pl.DataFrame | None:
    """Sample x feature protein counts for all proteins (samples with the input; 0 = input given, no hit)."""
    rows = long.filter((pl.col("protein_group") == ALL) & (pl.col("kind") == kind))
    available = _available(long, kind)
    if available.height == 0:
        return None
    if rows.height:
        wide = rows.pivot(on="feature", index="sample_id", values="value")
    else:
        wide = pl.DataFrame(schema={"sample_id": pl.String})
    columns = features if features is not None else sorted(c for c in wide.columns if c != "sample_id")
    wide = wide.with_columns([pl.lit(0, pl.Int64).alias(c) for c in columns if c not in wide.columns])
    rank = {sid: i for i, sid in enumerate(order)}
    table = available.join(wide, on="sample_id", how="left").select("sample_id", *columns).fill_null(0)
    return table.sort(pl.col("sample_id").replace_strict(rank, return_dtype=pl.Int64))


def ko_names(long: pl.DataFrame) -> pl.DataFrame:
    """ko, name: the most common eggNOG Preferred_name across all proteins with the KO (ties: first by name)."""
    rows = long.filter((pl.col("protein_group") == ALL) & (pl.col("kind") == "ko_name"))
    # splitn keeps any further ":" inside the name.
    parts = pl.col("feature").str.splitn(":", 2).struct.rename_fields(["ko", "name"]).alias("parts")
    totals = rows.with_columns(parts).unnest("parts").group_by("ko", "name").agg(pl.col("value").sum())
    best = totals.sort(["ko", "value", "name"], descending=[False, True, False])
    return best.unique("ko", keep="first", maintain_order=True).select(
        "ko", "name", pl.col("value").alias("proteins_with_name"))


def kegg_decoder(long: pl.DataFrame) -> tuple[list[str], pl.DataFrame]:
    """(KEGG-Decoder input lines `<name>_x<TAB>KO`, sample_id -> name); KEGG-Decoder splits genome names at "_"."""
    names = {sid: sid.replace("_", "-") for sid in long["sample_id"].unique().sort()}
    clashes = [n for n, k in Counter(names.values()).items() if k > 1]
    if clashes:
        raise InputError(f"sample IDs collide once '_' is replaced by '-' for KEGG-Decoder: {', '.join(clashes)}")
    rows = long.filter((pl.col("protein_group") == ALL) & (pl.col("kind") == "ko") & (pl.col("value") > 0))
    lines = [f"{names[sid]}_x\t{ko}" for sid, ko in rows.select("sample_id", "feature").sort("sample_id", "feature")
             .iter_rows()]
    return lines, pl.DataFrame({"sample_id": list(names), "kegg_decoder_name": list(names.values())})


def run_merge(samples: list[Sample], tally_dir: Path, out_dir: Path, allow_missing: bool = False) -> dict:
    """Write every merge output; returns the merge info also written to merge_info.json."""
    long, infos, missing = load_tallies(samples, tally_dir, allow_missing)
    out_dir.mkdir(parents=True, exist_ok=True)
    long.write_parquet(out_dir / "tally_long.parquet")
    sample_summary(long, samples).write_csv(out_dir / "samples.tsv", separator="\t")

    config = infos[0]["config"]
    bins = {"length_bin": bin_labels(tuple(config["length_edges"])),
            "exon_bin": bin_labels(tuple(config["exon_edges"]))}
    order = [s.sample_id for s in samples]
    written = []
    for kind in MATRIX_KINDS:
        table = matrix(long, kind, order, bins.get(kind))
        if table is not None:
            table.write_csv(out_dir / f"matrix_{kind}.tsv", separator="\t")
            written.append(kind)
    ko_names(long).write_csv(out_dir / "ko_names.tsv", separator="\t")
    lines, mapping = kegg_decoder(long)
    (out_dir / "kegg_decoder_input.tsv").write_text("\n".join(lines) + ("\n" if lines else ""))
    mapping.write_csv(out_dir / "kegg_decoder_samples.tsv", separator="\t")

    formats = Counter(f"{tool} {version}" for i in infos for tool, version in i["formats"].items())
    info = {"samples_in_sheet": len(samples), "samples_merged": len(infos), "missing": missing, "config": config,
            "eukscape_versions": sorted({i["eukscape"] for i in infos}), "formats": dict(formats),
            "matrices": written, "proteins": sum(i["proteins"] for i in infos)}
    (out_dir / "merge_info.json").write_text(json.dumps(info, indent=1) + "\n")
    return info
## === END: Outputs === ##
