"""The report's charts, one per file, drawn from stats tables. Not yet implemented: each
stub names the chart it draws."""

from pathlib import Path

import polars as pl

## === START: Layout rules === ##
MAX_GROUPS = 8
HEATMAP_ABOVE_SAMPLES = 60
GROUPS_ONLY_ABOVE_SAMPLES = 2000


def cap_groups(groups: list[str], sizes: dict[str, int], limit: int = MAX_GROUPS) -> list[str]:
    """Groups to draw: all if within the palette, else the largest limit-1 plus "other"."""
    raise NotImplementedError
## === END: Layout rules === ##


## === START: Charts === ##
def coverage_bars(coverage: pl.DataFrame, out_base: Path) -> list[Path]:
    """Share with eggNOG (wide, pale) and KO (narrow) per group; from report.py plot_overview panel (a)."""
    raise NotImplementedError


def cog_profile(cog: pl.DataFrame, out_base: Path) -> list[Path]:
    """% of COG-assigned proteins per category and group, S given as text; from report.py plot_cog."""
    raise NotImplementedError


def cazy_classes(classes: pl.DataFrame, out_base: Path) -> list[Path]:
    """CAZy classes per 1,000 proteins, grouped bars; from report.py plot_overview panel (b)."""
    raise NotImplementedError


def cazy_families(families: pl.DataFrame, top: int, out_base: Path) -> list[Path]:
    """Top families by group: dot plot up to MAX_GROUPS groups (plot_overview panel (c)), heatmap above."""
    raise NotImplementedError


def feature_heatmap(matrix: pl.DataFrame, samples: pl.DataFrame, group_by: str | None, top: int,
                    out_base: Path) -> list[Path]:
    """Top features x samples (per 1,000 proteins), samples ordered by group then protein count; groups only
    above GROUPS_ONLY_ABOVE_SAMPLES samples. New."""
    raise NotImplementedError


def prevalence_abundance(table: pl.DataFrame, top: int, out_base: Path) -> list[Path]:
    """Prevalence (% of samples) against pooled per-1,000 rate (log), top features labelled. New."""
    raise NotImplementedError


def bin_distribution(bins: pl.DataFrame, labels: list[str], title: str, out_base: Path) -> list[Path]:
    """One 100 % bar per group split by length or exon bin; from metaeuk_overview.py exon_panel."""
    raise NotImplementedError


def yield_scatter(samples: pl.DataFrame, color_by: str | None, out_base: Path) -> list[Path]:
    """Proteins against input Mb per sample, log-log, median-yield line; from metaeuk_overview.py yield_scatter
    with any sample column in place of basins."""
    raise NotImplementedError
## === END: Charts === ##
