"""Group statistics from a merge directory: pooled rates per 1,000 proteins, prevalence,
exact spread of per-sample rates, annotation coverage, and length / exon summaries, all from the stacked tally."""

import json
import math
from pathlib import Path

import polars as pl

from metavisualize.errors import InputError
from metavisualize.merge import SUMMARY_COLUMNS, combine
from metavisualize.tally import ALL, NO_GROUP

## === START: Names === ##
ALL_SAMPLES = "all samples"
NO_VALUE = "(no value)"
OTHER = "other"
# Groups that are leftovers rather than categories: drawn grey and listed last.
NEUTRAL_GROUPS = (OTHER, NO_VALUE, NO_GROUP)
KEYS = ["sample_id", "group"]
FEATURE_KINDS = ("cog", "ko", "cazy_family", "cazy_class")
# The stat row a sample has only when it had the input behind the kind ("not run" is not "no hits").
INPUT_OF = {"cog": "with_eggnog", "ko": "with_eggnog", "cazy_family": "with_cazy", "cazy_class": "with_cazy"}
# Denominator of pct_of_annotated: proteins with any feature of that kind.
ASSIGNED = {"cog": "with_cog", "ko": "with_ko", "cazy_family": "with_cazy", "cazy_class": "with_cazy"}
# Coverage measure -> (its stat, the stat that shows the input was given).
MEASURES = {"eggnog": ("with_eggnog", "with_eggnog"), "cog": ("with_cog", "with_eggnog"),
            "ko": ("with_ko", "with_eggnog"), "cazy": ("with_cazy", "with_cazy")}
QUANTILES = (("rate_min", 0.0), ("rate_q1", 0.25), ("rate_median", 0.5), ("rate_q3", 0.75), ("rate_max", 1.0))
FEATURE_SCHEMA = {"group": pl.String, "feature": pl.String, "proteins": pl.Int64, "per_1000": pl.Float64,
                  "pct_of_annotated": pl.Float64, "samples_present": pl.Int64, "samples_with_input": pl.Int64,
                  "prevalence_pct": pl.Float64, "samples_rated": pl.Int64,
                  **{name: pl.Float64 for name, _ in QUANTILES}}
STAT_COLUMNS = ["proteins", "with_eggnog", "with_cog", "with_ko", "with_cazy", "length_sum", "length_min",
                "length_max", "exons_counted", "exons_sum", "exons_min", "exons_max"]
## === END: Names === ##


## === START: Loading and grouping === ##
def load(merged_dir: Path) -> tuple[pl.DataFrame, pl.DataFrame, dict]:
    """(stacked tally, samples.tsv with every column as text, merge_info.json)."""
    merged_dir = Path(merged_dir)
    if not (merged_dir / "tally_long.parquet").is_file():
        raise InputError(f"{merged_dir}: no tally_long.parquet; run merge first")
    samples = pl.read_csv(merged_dir / "samples.tsv", separator="\t", infer_schema=False)
    info = json.loads((merged_dir / "merge_info.json").read_text())
    return pl.read_parquet(merged_dir / "tally_long.parquet"), samples, info


def assign_groups(long: pl.DataFrame, samples: pl.DataFrame, group_by: str | None) -> pl.DataFrame:
    """sample_id, group, kind, feature, value: grouped by a samples.tsv column, by protein group, or not at all.

    A sample column keeps the (all) protein rows; protein_group keeps the per-group rows instead.
    """
    if group_by is None:
        grouped = long.filter(pl.col("protein_group") == ALL).with_columns(pl.lit(ALL_SAMPLES).alias("group"))
    elif group_by == "protein_group":
        grouped = long.filter(pl.col("protein_group") != ALL).with_columns(pl.col("protein_group").alias("group"))
        if grouped.height == 0:
            raise InputError("--group-by protein_group: the tallies have no protein groups (give a protein_groups "
                             "column in the sheet, or --protein-groups to tally)")
    else:
        usable = [c for c in samples.columns if c != "sample_id" and c not in SUMMARY_COLUMNS]
        if group_by not in usable:
            raise InputError(f"--group-by {group_by}: not a sample sheet column; choose from protein_group, "
                             + ", ".join(usable))
        lookup = samples.select("sample_id", pl.col(group_by).fill_null("").alias("group")).with_columns(
            pl.when(pl.col("group").str.strip_chars() == "").then(pl.lit(NO_VALUE)).otherwise(pl.col("group"))
            .alias("group"))
        grouped = long.filter(pl.col("protein_group") == ALL).join(lookup, on="sample_id", how="inner")
    return grouped.select("sample_id", "group", "kind", "feature", "value")


def pool_groups(grouped: pl.DataFrame, keep: list[str]) -> pl.DataFrame:
    """Groups not in keep merged into "other", each value by its exact merge rule."""
    renamed = grouped.with_columns(
        pl.when(pl.col("group").is_in(keep)).then(pl.col("group")).otherwise(pl.lit(OTHER)).alias("group"))
    return combine(renamed, by=("sample_id", "group", "kind", "feature")).select(
        "sample_id", "group", "kind", "feature", "value")


def group_sizes(grouped: pl.DataFrame) -> dict[str, tuple[int, int]]:
    """group -> (samples, proteins)."""
    rows = _stat(grouped, "proteins").group_by("group").agg(pl.len(), pl.col("value").sum())
    return {g: (int(n), int(p)) for g, n, p in rows.iter_rows()}


def group_order(grouped: pl.DataFrame) -> list[str]:
    """Groups by protein count, largest first; leftover groups (other, no value, none) last."""
    sizes = group_sizes(grouped)
    return sorted(sizes, key=lambda g: (g in NEUTRAL_GROUPS, -sizes[g][1], g))
## === END: Loading and grouping === ##


## === START: Helpers === ##
def _stat(grouped: pl.DataFrame, feature: str) -> pl.DataFrame:
    """sample_id, group, value of one stat."""
    return grouped.filter((pl.col("kind") == "stat") & (pl.col("feature") == feature)).select(*KEYS, "value")


def _eligible(grouped: pl.DataFrame, marker: str) -> pl.DataFrame:
    """sample_id, group, proteins for the (sample, group) pairs that had the input marked by `marker`."""
    proteins = _stat(grouped, "proteins").rename({"value": "proteins"})
    return proteins.join(_stat(grouped, marker).select(KEYS), on=KEYS, how="semi")


def _stats_wide(grouped: pl.DataFrame) -> pl.DataFrame:
    """One row per (sample, group) with every stat as a column (null when absent)."""
    wide = grouped.filter(pl.col("kind") == "stat").pivot(on="feature", index=KEYS, values="value")
    return wide.with_columns([pl.lit(None, pl.Int64).alias(c) for c in STAT_COLUMNS if c not in wide.columns])


def quantiles(nonzero: list[float], n: int) -> list[float]:
    """min, Q1, median, Q3, max (linear interpolation, numpy's default) of n values: n - len(nonzero) zeros plus
    the sorted nonzero values. Exact without materialising the zeros of a sparse sample x feature matrix."""
    zeros = n - len(nonzero)

    def at(k: int) -> float:
        """The k-th smallest of the n values."""
        return 0.0 if k < zeros else nonzero[k - zeros]
    out = []
    for _, q in QUANTILES:
        pos = q * (n - 1)
        lo = math.floor(pos)
        hi = min(lo + 1, n - 1)
        out.append(round(at(lo) + (pos - lo) * (at(hi) - at(lo)), 3))
    return out
## === END: Helpers === ##


## === START: Feature statistics === ##
def _spread(counts: pl.DataFrame, eligible: pl.DataFrame, min_proteins: int) -> pl.DataFrame:
    """group, feature, rate_min .. rate_max over the samples with at least min_proteins proteins in the group."""
    rated = eligible.filter(pl.col("proteins") >= min_proteins)
    n = dict(rated.group_by("group").agg(pl.len()).iter_rows())
    rates = (counts.join(rated.select(KEYS), on=KEYS, how="semi").filter(pl.col("value") > 0)
             .with_columns((1000 * pl.col("value") / pl.col("proteins")).alias("rate"))
             .group_by("group", "feature").agg(pl.col("rate").sort()))
    schema = {"group": pl.String, "feature": pl.String, **{name: pl.Float64 for name, _ in QUANTILES}}
    rows = [(g, f, *quantiles(r, n[g])) for g, f, r in rates.iter_rows()]
    return pl.DataFrame(rows, schema=schema, orient="row") if rows else pl.DataFrame(schema=schema)


def feature_table(grouped: pl.DataFrame, kind: str, min_proteins: int = 100) -> pl.DataFrame:
    """Per group and feature: pooled proteins and rate per 1,000, share of annotated proteins, prevalence among
    samples with the input, and the spread of per-sample rates (samples with >= min_proteins proteins)."""
    eligible = _eligible(grouped, INPUT_OF[kind])
    if eligible.height == 0:
        return pl.DataFrame(schema=FEATURE_SCHEMA)
    counts = grouped.filter(pl.col("kind") == kind).join(eligible, on=KEYS, how="inner")
    totals = eligible.group_by("group").agg(pl.col("proteins").sum().alias("group_proteins"),
                                            pl.len().alias("samples_with_input"))
    annotated = _stat(grouped, ASSIGNED[kind]).join(eligible.select(KEYS), on=KEYS, how="semi") \
        .group_by("group").agg(pl.col("value").sum().alias("annotated"))
    rated = eligible.filter(pl.col("proteins") >= min_proteins).group_by("group").agg(pl.len().alias("samples_rated"))
    table = (counts.group_by("group", "feature")
             .agg(pl.col("value").sum().alias("proteins"), (pl.col("value") > 0).sum().alias("samples_present"))
             .join(totals, on="group").join(annotated, on="group", how="left")
             .join(rated, on="group", how="left")
             .with_columns(
                 per_1000=(1000 * pl.col("proteins") / pl.col("group_proteins")).round(3),
                 pct_of_annotated=pl.when(pl.col("annotated") > 0)
                 .then((100 * pl.col("proteins") / pl.col("annotated")).round(2)),
                 prevalence_pct=(100 * pl.col("samples_present") / pl.col("samples_with_input")).round(2),
                 samples_rated=pl.col("samples_rated").fill_null(0))
             .join(_spread(counts, eligible, min_proteins), on=["group", "feature"], how="left"))
    # A feature found in no rated sample has rate 0 in all of them.
    table = table.with_columns([pl.when(pl.col("samples_rated") > 0).then(pl.col(c).fill_null(0.0)).alias(c)
                                for c, _ in QUANTILES])
    return (table.select([pl.col(c).cast(t) for c, t in FEATURE_SCHEMA.items()])
            .sort(["group", "per_1000", "feature"], descending=[False, True, False]))


def top_features(table: pl.DataFrame, by: str, n: int) -> list[str]:
    """The n features with the highest `by` in any group, ties broken by name."""
    best = table.group_by("feature").agg(pl.col(by).max()).sort([by, "feature"], descending=[True, False])
    return best.head(n)["feature"].to_list()


def sample_rates(grouped: pl.DataFrame, kind: str, features: list[str]) -> tuple[pl.DataFrame, pl.DataFrame]:
    """(samples with the input: sample_id, group, proteins; their per-1,000 rates of `features`)."""
    eligible = _eligible(grouped, INPUT_OF[kind])
    rates = (grouped.filter((pl.col("kind") == kind) & pl.col("feature").is_in(features))
             .join(eligible, on=KEYS, how="inner")
             .select(*KEYS, "feature", (1000 * pl.col("value") / pl.col("proteins")).alias("rate")))
    return eligible, rates
## === END: Feature statistics === ##


## === START: Coverage, length and exons === ##
def coverage(grouped: pl.DataFrame) -> pl.DataFrame:
    """Per group: samples, proteins, pooled % with eggNOG / COG / KO / CAZy over the samples that had the input,
    the median of per-sample %, and how many samples had eggNOG and dbCAN results."""
    wide = _stats_wide(grouped)
    aggs = [pl.len().alias("samples"), pl.col("proteins").sum().alias("proteins")]
    for name, (stat, marker) in MEASURES.items():
        has = pl.col(marker).is_not_null()
        den = pl.col("proteins").filter(has).sum()
        aggs.append(pl.when(den > 0).then((100 * pl.col(stat).filter(has).sum() / den).round(2))
                    .alias(f"pct_{name}"))
        aggs.append((100 * pl.col(stat) / pl.col("proteins")).filter(has & (pl.col("proteins") > 0)).median()
                    .round(2).alias(f"sample_median_pct_{name}"))
    aggs += [pl.col("with_eggnog").is_not_null().sum().alias("samples_with_eggnog"),
             pl.col("with_cazy").is_not_null().sum().alias("samples_with_dbcan")]
    return wide.group_by("group").agg(aggs)


def length_exon_summary(grouped: pl.DataFrame) -> pl.DataFrame:
    """Per group: protein length and exons per protein, min / mean / max, merged exactly from the tallies."""
    wide = _stats_wide(grouped)
    counted = pl.col("exons_counted").sum()
    return wide.group_by("group").agg(
        pl.col("proteins").sum(),
        pl.col("length_min").min(),
        (pl.col("length_sum").sum() / pl.col("proteins").sum()).round(1).alias("length_mean"),
        pl.col("length_max").max(),
        counted.alias("exons_counted"),
        pl.col("exons_min").min(),
        pl.when(counted > 0).then((pl.col("exons_sum").sum() / counted).round(3)).alias("exons_mean"),
        pl.col("exons_max").max())


def bins(grouped: pl.DataFrame, kind: str, labels: list[str]) -> pl.DataFrame:
    """group, bin, proteins, pct of the group's binned proteins, bins in label order."""
    rows = (grouped.filter(pl.col("kind") == kind).group_by("group", "feature")
            .agg(pl.col("value").sum().alias("proteins")).rename({"feature": "bin"}))
    totals = rows.group_by("group").agg(pl.col("proteins").sum().alias("total"))
    rank = {label: i for i, label in enumerate(labels)}
    return (rows.join(totals, on="group").with_columns((100 * pl.col("proteins") / pl.col("total")).round(2)
                                                       .alias("pct"))
            .sort(pl.col("group"), pl.col("bin").replace_strict(rank, default=len(rank), return_dtype=pl.Int64))
            .select("group", "bin", "proteins", "pct"))
## === END: Coverage, length and exons === ##
