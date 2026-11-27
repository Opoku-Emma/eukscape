"""Group statistics: grouping, pooled rates, prevalence, exact spread, coverage and length / exon summaries."""

import random

import polars as pl
import pytest
from conftest import write_synthetic_merged

from metavisualize import stats
from metavisualize.errors import InputError


def by(table, group, feature=None):
    """The row of a group (and feature) as a dict."""
    rows = table.filter(pl.col("group") == group)
    if feature is not None:
        rows = rows.filter(pl.col("feature") == feature)
    assert rows.height == 1
    return rows.row(0, named=True)


def test_quantiles_match_linear_interpolation():
    assert stats.quantiles([2.0, 5.0], 5) == [0.0, 0.0, 0.0, 2.0, 5.0]
    assert stats.quantiles([1.0, 2.0, 3.0], 4) == [0.0, 0.75, 1.5, 2.25, 3.0]
    rng = random.Random(3)
    values = sorted([0.0] * 7 + [rng.uniform(1, 50) for _ in range(13)])
    expected = [round(pl.Series(values).quantile(q, interpolation="linear"), 3) for _, q in stats.QUANTILES]
    assert stats.quantiles([v for v in values if v > 0], len(values)) == expected


def test_group_by_sample_column(merged_groups):
    long, samples, _ = stats.load(merged_groups)
    grouped = stats.assign_groups(long, samples, "basin")
    assert stats.group_order(grouped) == ["Atlantic", "Pacific"]
    cog = stats.feature_table(grouped, "cog", min_proteins=1)
    k = by(cog, "Atlantic", "K")
    assert k["proteins"] == 1 and k["per_1000"] == 250.0 and k["pct_of_annotated"] == 50.0
    assert k["prevalence_pct"] == 100.0 and k["rate_median"] == 250.0
    # Pacific had no eggNOG file: no COG rows at all, rather than zeros.
    assert "Pacific" not in set(cog["group"])
    assert by(stats.feature_table(grouped, "ko", 1), "Atlantic", "K00001")["pct_of_annotated"] == 100.0


def test_coverage_and_lengths(merged_groups):
    long, samples, _ = stats.load(merged_groups)
    grouped = stats.assign_groups(long, samples, "basin")
    cov = stats.coverage(grouped)
    assert by(cov, "Atlantic")["pct_eggnog"] == 75.0 and by(cov, "Atlantic")["pct_cazy"] == 50.0
    pacific = by(cov, "Pacific")
    assert pacific["pct_eggnog"] is None and pacific["samples_with_eggnog"] == 0 and pacific["proteins"] == 2
    lengths = by(stats.length_exon_summary(grouped), "Atlantic")
    assert (lengths["length_min"], lengths["length_max"], lengths["exons_mean"]) == (99, 1000, 4.25)
    shares = stats.bins(grouped, "length_bin", ["<100", "100-299", "300-999", ">=1000"])
    assert shares.filter(pl.col("group") == "Atlantic")["pct"].to_list() == [25.0] * 4


def test_group_by_protein_group(merged_groups):
    long, samples, _ = stats.load(merged_groups)
    grouped = stats.assign_groups(long, samples, "protein_group")
    assert stats.group_order(grouped) == ["Fungi", "Other", "(none)"]
    assert by(stats.feature_table(grouped, "cog", 1), "Fungi", "K")["per_1000"] == 500.0
    pooled = stats.pool_groups(grouped, ["Fungi"])
    summary = by(stats.length_exon_summary(pooled), "other")
    assert summary["proteins"] == 2 and summary["length_min"] == 300  # P3 and P4, min merged exactly


def test_bad_group_by(merged_groups):
    long, samples, _ = stats.load(merged_groups)
    with pytest.raises(InputError, match="not a sample sheet column"):
        stats.assign_groups(long, samples, "proteins")


def test_spread_against_brute_force(tmp_path):
    """Spread from nonzero rates plus a zero count equals quantiles over the full zero-filled sample list."""
    long, samples, _ = stats.load(write_synthetic_merged(tmp_path / "m", n_samples=60, n_groups=3))
    grouped = stats.assign_groups(long, samples, "basin")
    table = stats.feature_table(grouped, "ko", min_proteins=1000)
    row = by(table, "basin_0", "K00001")
    proteins = {s: v for s, g, v in stats._stat(grouped, "proteins").iter_rows() if g == "basin_0" and v >= 1000}
    counts = {s: v for s, g, k, f, v in grouped.iter_rows() if k == "ko" and f == "K00001" and g == "basin_0"}
    rates = pl.Series([1000 * counts.get(s, 0) / p for s, p in proteins.items()])
    assert row["samples_rated"] == len(proteins)
    for name, q in stats.QUANTILES:
        assert row[name] == pytest.approx(rates.quantile(q, interpolation="linear"), abs=1e-3)
