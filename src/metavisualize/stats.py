"""Group statistics from the merged tally: pooled rates, prevalence, spread of per-sample
rates, top features, coverage and length / exon summaries. Not yet implemented: signatures fix the contracts."""

import polars as pl

## === START: Grouping === ##
GROUP_COLUMN = "group"


def assign_groups(long: pl.DataFrame, samples: pl.DataFrame, group_by: str | None) -> pl.DataFrame:
    """The tally with a `group` column: a samples.tsv column, the protein group, or one dataset-wide group.

    For a sample column, only the (all) protein rows are kept; for protein_group, the (all) rows are dropped.
    """
    raise NotImplementedError
## === END: Grouping === ##


## === START: Statistics === ##
def pooled(grouped: pl.DataFrame, kind: str) -> pl.DataFrame:
    """group, feature, proteins (sum), per_1000 (1000 x sum / sum of the group's proteins); ported from Tally."""
    raise NotImplementedError


def prevalence(grouped: pl.DataFrame, kind: str) -> pl.DataFrame:
    """group, feature, samples_present (count >= 1), samples_with_input, prevalence_pct."""
    raise NotImplementedError


def rate_spread(grouped: pl.DataFrame, kind: str, min_proteins: int) -> pl.DataFrame:
    """group, feature, rate_min / q1 / median / q3 / max of per-sample per-1,000 rates (samples >= min_proteins).

    Exact: quantiles across samples come from the complete sample x feature counts, not merged summaries.
    """
    raise NotImplementedError


def top_features(table: pl.DataFrame, by: str, n: int) -> pl.DataFrame:
    """The n features with the highest `by` (per_1000 or prevalence_pct) in any group, ties broken by name."""
    raise NotImplementedError


def coverage(grouped: pl.DataFrame) -> pl.DataFrame:
    """group, proteins, pct_eggnog / cog / ko / cazy, pooled over the samples that had each input; ported from
    report.py group_table."""
    raise NotImplementedError


def length_exon_summary(grouped: pl.DataFrame) -> pl.DataFrame:
    """group, length_min / mean / max, exons_min / mean / max, and the share of proteins in each bin."""
    raise NotImplementedError
## === END: Statistics === ##
