"""The report's charts, one per file, drawn from stats tables with the shared style.
The form follows the counts: bars for few groups, heatmaps for many, small multiples where a scatter needs colour."""

import math
import textwrap
from pathlib import Path

import polars as pl
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter

from eukscape import style

## === START: Layout rules === ##
MAX_GROUPS = 8
GROUPED_BARS_MAX = 4
SAMPLE_LABELS_MAX = 60
GROUPS_ONLY_ABOVE_SAMPLES = 2000
HEATMAP_CAP_QUANTILE = 0.99
# Above this many points in a panel, dots are drawn small, translucent and without edges (white edges on dense
# clusters make the densest region look empty) and rasterised, so the SVG stays small.
DENSE_POINTS = 1500
COVERAGE = [("pct_eggnog", "eggNOG hit"), ("pct_cog", "COG category"), ("pct_ko", "KEGG KO"),
            ("pct_cazy", "CAZyme (dbCAN)")]
AXIS = {"fontsize": 8.5, "color": style.INK_SECONDARY}


def short(label: str, width: int = 46) -> str:
    """A label cut to width characters with an ellipsis."""
    return textwrap.shorten(label, width=width, placeholder="…")


def _left_margin(labels: list[str]) -> float:
    """Inches for horizontal tick labels of this length."""
    return min(4.2, 0.35 + 0.065 * max((len(x) for x in labels), default=4))


def _legend_above(ax, handles, title: str | None = None, ncol: int | None = None) -> None:
    """A frameless legend in one row (or a few) just above the plot."""
    ax.legend(handles=handles, title=title, title_fontsize=8, fontsize=8, frameon=False, loc="lower left",
              bbox_to_anchor=(0, 1.01), ncol=ncol or min(len(handles), 4), labelcolor=style.INK_SECONDARY,
              handlelength=1.2, columnspacing=1.2, alignment="left")


def _bottom_labels(axes, used: int, cols: int, label: str) -> None:
    """x tick labels and axis label on every used panel with no used panel beneath it (sharex hides the rest)."""
    flat = axes.ravel()
    for i in range(used):
        if i + cols >= used:
            flat[i].xaxis.set_tick_params(labelbottom=True)
            flat[i].set_xlabel(label, **AXIS)


def _dots(n: int, size: float) -> dict:
    """Scatter style for n points: edged dots, or small rasterised ones when dense."""
    if n > DENSE_POINTS:
        return {"s": size * 0.4, "alpha": 0.35, "linewidths": 0, "rasterized": True}
    return {"s": size, "alpha": 0.75, "edgecolors": style.BACKGROUND, "linewidths": 0.6}


def _swatches(groups: list[str], colors: dict[str, str]) -> list[Patch]:
    """Legend patches for groups."""
    return [Patch(facecolor=colors[g], label=short(g, 30)) for g in groups]


# Log-axis tick steps, densest first, and the smallest gap (in decades) between neighbouring ticks of each.
LOG_SUBS = [((1, 2, 3, 5), math.log10(1.5)), ((1, 3), math.log10(3)), ((1,), 1.0)]
# Room a tick label needs along its axis, in inches: x labels are side by side ("0.005"), y labels stacked.
LOG_LABEL_ROOM = {"x": 0.42, "y": 0.18}


def _plain_log(ax, axes: str = "xy") -> None:
    """Log axes with plain numbers (3,000 rather than 3 x 10^3), ticked as densely as the axis length allows.
    Call once the limits are final: the tick steps depend on how many decades each inch holds."""
    plain = FuncFormatter(lambda v, _: f"{v:,.0f}" if v >= 1 else f"{v:g}")
    box = ax.get_position()
    fig_w, fig_h = ax.figure.get_size_inches()
    for name in axes:
        axis = ax.xaxis if name == "x" else ax.yaxis
        lo, hi = ax.get_xlim() if name == "x" else ax.get_ylim()
        inches = box.width * fig_w if name == "x" else box.height * fig_h
        per_decade = inches / max(math.log10(hi / max(lo, 1e-12)), 1e-9)
        # 1, 2, 3, 5 over a short range; over five decades their labels would run together.
        subs = next((s for s, gap in LOG_SUBS if gap * per_decade >= LOG_LABEL_ROOM[name]), LOG_SUBS[-1][0])
        axis.set_major_locator(LogLocator(base=10, subs=subs))
        axis.set_major_formatter(plain)
        axis.set_minor_formatter(NullFormatter())


def _label_points(ax, points: list[tuple[str, float, float]]) -> None:
    """Name points from the first, left of the point or right of it where the left runs out of the axes; a label
    that would overlap one already placed is skipped. Call once limits and subplot positions are final."""
    renderer = ax.figure.canvas.get_renderer()
    frame = ax.get_window_extent(renderer)
    placed = []
    for label, x, y in points:
        for offset, align in ((-5, "right"), (5, "left")):
            text = ax.annotate(label, (x, y), xytext=(offset, 0), textcoords="offset points", ha=align,
                               va="center", fontsize=6.5, color=style.INK_SECONDARY)
            box = text.get_window_extent(renderer).padded(1.5)
            inside = frame.x0 <= box.x0 and box.x1 <= frame.x1 and frame.y0 <= box.y0 and box.y1 <= frame.y1
            if inside and not any(box.overlaps(other) for other in placed):
                placed.append(box)
                break
            text.remove()
## === END: Layout rules === ##


## === START: Coverage === ##
def coverage_bars(cov: pl.DataFrame, groups: list[str], colors: dict[str, str], subtitle: str, out_base: Path,
                  formats: tuple[str, ...]) -> list[Path]:
    """Small multiples, one per annotation type: % of each group's proteins annotated, value at the bar tip."""
    rows = {r["group"]: r for r in cov.iter_rows(named=True)}
    labels = [short(g, 30) for g in groups]
    height = 1.5 + 0.34 * len(groups)
    left = _left_margin(labels)
    fig, axes = style.figure(left + 10, height, "Annotation coverage", subtitle, left=left, top=1.05, bottom=0.5,
                             ncols=len(COVERAGE), sharey=True)
    for ax, (column, title) in zip(axes, COVERAGE):
        for y, group in enumerate(groups):
            value = rows.get(group, {}).get(column)
            if value is None:
                ax.text(2, y, "no input", va="center", fontsize=7.5, color=style.INK_MUTED)
                continue
            ax.barh(y, value, height=0.62, color=colors[group])
            ax.text(value + 2, y, f"{value:.1f}%", va="center", fontsize=7.5, color=style.INK_SECONDARY)
        ax.set_xlim(0, 125)
        ax.set_xticks([0, 50, 100], ["0", "50", "100%"])
        ax.set_title(title, loc="left", fontsize=9.5, color=style.INK_PRIMARY)
        style.tidy(ax, "x")
    axes[0].set_yticks(range(len(groups)), labels)
    axes[0].invert_yaxis()
    fig.subplots_adjust(wspace=0.12)
    return style.save(fig, out_base, formats)
## === END: Coverage === ##


## === START: Features by group === ##
def feature_by_group(values: pl.DataFrame, features: list[str], labels: dict[str, str], groups: list[str],
                     colors: dict[str, str], title: str, subtitle: str, xlabel: str, out_base: Path,
                     formats: tuple[str, ...], note: str | None = None) -> list[Path]:
    """Features x groups (values: group, feature, value): bars for one group, grouped bars up to four, a heatmap
    above that."""
    if not features:
        return []
    table = {(g, f): v for g, f, v in values.select("group", "feature", "value").iter_rows()}
    names = [short(labels.get(f, f)) for f in features]
    if len(groups) > GROUPED_BARS_MAX:
        return _group_heatmap(table, features, names, groups, title, subtitle, xlabel, out_base, formats, note)
    n_g = len(groups)
    row = 0.24 if n_g == 1 else 0.13 * n_g + 0.1
    left = _left_margin(names)
    top = 1.0 if n_g == 1 else 1.3
    fig, ax = style.figure(left + 6.5, top + 0.65 + row * len(features), title, subtitle, left=left, right=0.6,
                           top=top, bottom=0.65)
    band = 0.8
    for k, group in enumerate(groups):
        ys = [i + (k - (n_g - 1) / 2) * band / n_g for i in range(len(features))]
        xs = [table.get((group, f), 0.0) or 0.0 for f in features]
        ax.barh(ys, xs, height=band / n_g * 0.84, color=colors[group], label=group)
        if n_g == 1:
            for y, x in zip(ys, xs):
                ax.text(x, y, f"  {x:,.1f}", va="center", fontsize=7, color=style.INK_SECONDARY)
    ax.set_yticks(range(len(features)), names)
    ax.set_ylim(len(features) - 0.5, -0.5)
    ax.set_xlabel(xlabel, **AXIS)
    ax.margins(x=0.08)
    style.tidy(ax, "x")
    if n_g > 1:
        _legend_above(ax, _swatches(groups, colors))
    if note:
        fig.text(1 - 0.12 / fig.get_figwidth(), 0.08 / fig.get_figheight(), note, ha="right", va="bottom",
                 fontsize=7.5, color=style.INK_SECONDARY)
    return style.save(fig, out_base, formats)


def _group_heatmap(table, features, names, groups, title, subtitle, xlabel, out_base, formats, note) -> list[Path]:
    """Features x groups as a heatmap on the sequential ramp, for more groups than bars can carry."""
    matrix = [[table.get((g, f), 0.0) or 0.0 for g in groups] for f in features]
    left = _left_margin(names)
    width = left + 0.5 * len(groups) + 1.6
    bottom = 0.4 + 0.065 * max(len(short(g, 30)) for g in groups)
    fig, ax = style.figure(max(width, 6), 1.1 + bottom + 0.24 * len(features), title, subtitle, left=left,
                           right=max(width, 6) - left - 0.5 * len(groups), top=1.1, bottom=bottom)
    image = ax.imshow(matrix, aspect="auto", cmap=style.sequential(), vmin=0, interpolation="nearest")
    ax.set_yticks(range(len(features)), names)
    ax.set_xticks(range(len(groups)), [short(g, 30) for g in groups], rotation=60, ha="right")
    style.tidy(ax, "")
    bar = fig.colorbar(image, ax=ax, fraction=0.04, pad=0.03)
    bar.set_label(xlabel, **AXIS)
    bar.outline.set_visible(False)
    bar.ax.tick_params(labelsize=7.5, colors=style.INK_MUTED, labelcolor=style.INK_SECONDARY)
    if note:
        fig.text(0.12 / fig.get_figwidth(), 0.08 / fig.get_figheight(), note, fontsize=7.5,
                 color=style.INK_SECONDARY)
    return style.save(fig, out_base, formats)
## === END: Features by group === ##


## === START: Samples === ##
def sample_heatmap(rates: pl.DataFrame, samples: list[str], sample_group: dict[str, str], features: list[str],
                   labels: dict[str, str], groups: list[str], colors: dict[str, str], title: str, subtitle: str,
                   out_base: Path, formats: tuple[str, ...]) -> list[Path]:
    """Top features x samples (per 1,000 proteins), samples ordered by group, a group colour strip on top."""
    if not features or not samples:
        return []
    value = {(s, f): r for s, f, r in rates.select("sample_id", "feature", "rate").iter_rows()}
    matrix = [[value.get((s, f), 0.0) for s in samples] for f in features]
    names = [short(labels.get(f, f)) for f in features]
    left = _left_margin(names)
    plot_w = min(12.0, max(3.0, 0.16 * len(samples)))
    show_ids = len(samples) <= SAMPLE_LABELS_MAX
    bottom = (0.35 + 0.06 * max(len(s) for s in samples)) if show_ids else 0.55
    top = 1.45 if len(groups) > 1 else 1.0
    height = top + 0.2 + bottom + 0.22 * len(features)
    fig, ax = style.figure(left + plot_w + 1.4, height, title, subtitle, left=left, right=1.4, top=top + 0.2,
                           bottom=bottom)
    # A few extreme cells (a small sample where one protein is a large share) would turn the rest pale: the scale
    # stops at the 99th percentile of the nonzero cells and the colour bar marks the cap.
    nonzero = sorted(v for row in matrix for v in row if v > 0)
    cap = nonzero[min(len(nonzero) - 1, int(HEATMAP_CAP_QUANTILE * len(nonzero)))] if nonzero else 1.0
    capped = bool(nonzero) and nonzero[-1] > cap
    image = ax.imshow(matrix, aspect="auto", cmap=style.sequential(), vmin=0, vmax=cap, interpolation="nearest")
    ax.set_yticks(range(len(features)), names)
    if show_ids:
        ax.set_xticks(range(len(samples)), samples, rotation=90, fontsize=6.5)
    else:
        ax.set_xticks([])
        ax.set_xlabel(f"{len(samples):,} samples, ordered by group", **AXIS)
    style.tidy(ax, "")
    bar = fig.colorbar(image, ax=ax, fraction=0.03, pad=0.02, extend="max" if capped else "neither")
    bar.set_label(f"proteins per 1,000 (capped at {cap:,.3g})" if capped else "proteins per 1,000", **AXIS)
    bar.outline.set_visible(False)
    bar.ax.tick_params(labelsize=7.5, colors=style.INK_MUTED, labelcolor=style.INK_SECONDARY)
    # Group strip: one cell per sample in its group colour, directly above the matrix (placed after the colour
    # bar, which narrows the matrix).
    box = ax.get_position()
    strip = fig.add_axes([box.x0, box.y1 + 0.04 / height, box.width, 0.12 / height])
    index = {g: i for i, g in enumerate(groups)}
    strip.imshow([[index[sample_group[s]] for s in samples]], aspect="auto", interpolation="nearest",
                  cmap=ListedColormap([colors[g] for g in groups]), vmin=0, vmax=max(len(groups) - 1, 1))
    strip.set_axis_off()
    if len(groups) > 1:
        _legend_above(strip, _swatches(groups, colors), ncol=min(len(groups), 6))
    return style.save(fig, out_base, formats)


def prevalence_abundance(table: pl.DataFrame, groups: list[str], colors: dict[str, str], labels: dict[str, str],
                         title: str, subtitle: str, out_base: Path, formats: tuple[str, ...],
                         n_labels: int = 5) -> list[Path]:
    """Prevalence (% of samples) against pooled rate per 1,000 (log), one panel per group, top features named."""
    table = table.filter(pl.col("per_1000") > 0)
    if table.height == 0:
        return []
    cols = min(len(groups), 4)
    rows = math.ceil(len(groups) / cols)
    fig, axes = style.figure(3.3 * cols + 0.9, 2.8 * rows + 1.5, title, subtitle, left=0.75, right=0.2, top=1.0,
                             bottom=0.65, nrows=rows, ncols=cols, sharex=True, sharey=True, squeeze=False)
    flat = axes.ravel()
    for ax, group in zip(flat, groups):
        part = table.filter(pl.col("group") == group)
        ax.scatter(part["prevalence_pct"], part["per_1000"], color=colors[group], **_dots(part.height, 16))
        ax.set_title(short(group, 34), loc="left", fontsize=9, color=style.INK_PRIMARY)
        ax.set_yscale("log")
        ax.set_xlim(-3, 105)
        style.tidy(ax, "both")
    for ax in flat[len(groups):]:
        ax.set_axis_off()
    _bottom_labels(axes, len(groups), cols, "prevalence (% of samples)")
    for ax in axes[:, 0]:
        ax.set_ylabel("per 1,000 proteins (log)", **AXIS)
    fig.subplots_adjust(hspace=0.35, wspace=0.08)
    # Ticks and labels need the final shared limits and panel positions, so they come after every panel is drawn.
    for ax, group in zip(flat, groups):
        _plain_log(ax, "y")
        top = table.filter(pl.col("group") == group).sort(["per_1000", "feature"], descending=[True, False])
        _label_points(ax, [(short(labels.get(f, f), 22), x, y) for f, x, y in
                           top.head(n_labels).select("feature", "prevalence_pct", "per_1000").iter_rows()])
    return style.save(fig, out_base, formats)
## === END: Samples === ##


## === START: Distributions and yield === ##
def bin_distribution(table: pl.DataFrame, labels: list[str], groups: list[str], title: str, subtitle: str,
                     legend_title: str, out_base: Path, formats: tuple[str, ...]) -> list[Path]:
    """One 100 % bar per group split into ordered bins (blue ramp, light to dark), shares printed where they fit."""
    if table.height == 0:
        return []
    pct = {(g, b): p for g, b, p in table.select("group", "bin", "pct").iter_rows()}
    shades = style.ordinal(len(labels))
    names = [short(g, 30) for g in groups]
    left = _left_margin(names)
    fig, ax = style.figure(left + 7.5, 1.85 + 0.42 * len(groups), title, subtitle, left=left, top=1.35,
                           bottom=0.55)
    for y, group in enumerate(groups):
        start = 0.0
        for k, label in enumerate(labels):
            share = pct.get((group, label), 0.0)
            if share <= 0:
                continue
            # A white edge is the surface gap between touching segments.
            ax.barh(y, share, left=start, height=0.62, color=shades[k], edgecolor=style.BACKGROUND, linewidth=1.5)
            if share >= 7:
                ax.text(start + share / 2, y, f"{share:.0f}%", ha="center", va="center", fontsize=7.5,
                        color=style.label_ink(shades[k]))
            start += share
    ax.set_yticks(range(len(groups)), names)
    ax.set_ylim(len(groups) - 0.5, -0.5)
    ax.set_xlim(0, 100)
    ax.set_xlabel("% of the group's proteins", **AXIS)
    style.tidy(ax, "")
    _legend_above(ax, [Patch(facecolor=c, label=b) for c, b in zip(shades, labels)], title=legend_title,
                  ncol=len(labels))
    return style.save(fig, out_base, formats)


def yield_scatter(points: pl.DataFrame, groups: list[str], colors: dict[str, str], subtitle: str, out_base: Path,
                  formats: tuple[str, ...]) -> list[Path]:
    """Proteins against input Mb per sample (log-log) with the median yield line; colour for up to three groups,
    one panel per group (others in grey) above that."""
    points = points.filter((pl.col("input_mb") > 0) & (pl.col("proteins") > 0))
    if points.height == 0:
        return []
    per_mb = (points["proteins"] / points["input_mb"]).median()
    lo, hi = points["input_mb"].min(), points["input_mb"].max()
    panels = [None] if len(groups) <= style.SCATTER_MAX else groups
    cols = min(len(panels), 4)
    rows = math.ceil(len(panels) / cols)
    fig, axes = style.figure(3.4 * cols + 1.0 if cols > 1 else 7.0, (2.9 if cols > 1 else 5.0) * rows + 1.4,
                             "Proteins per sample against input", subtitle, left=0.8, right=0.25, top=1.0,
                             bottom=0.65, nrows=rows, ncols=cols, sharex=True, sharey=True, squeeze=False)
    flat = axes.ravel()
    for ax, panel in zip(flat, panels):
        shown = groups if panel is None else [panel]
        if panel is not None:
            ax.scatter(points["input_mb"], points["proteins"], s=10, color=style.BACKGROUND_POINTS, linewidths=0)
        for group in shown:
            part = points.filter(pl.col("group") == group)
            ax.scatter(part["input_mb"], part["proteins"], s=18, color=colors[group], alpha=0.8,
                       edgecolors=style.BACKGROUND, linewidths=0.6, label=f"{short(group, 26)} ({part.height:,})")
        ax.plot([lo, hi], [per_mb * lo, per_mb * hi], color=style.INK_MUTED, linewidth=1)
        ax.set_xscale("log")
        ax.set_yscale("log")
        if panel is not None:
            ax.set_title(short(panel, 34), loc="left", fontsize=9, color=style.INK_PRIMARY)
        style.tidy(ax, "both")
    for ax in flat[len(panels):]:
        ax.set_axis_off()
    _bottom_labels(axes, len(panels), cols, "input sequence (Mb, log)")
    for ax in axes[:, 0]:
        ax.set_ylabel("proteins (log)", **AXIS)
    note = f"grey line: median yield, {per_mb:,.0f} proteins per Mb"
    fig.text(1 - 0.12 / fig.get_figwidth(), 0.08 / fig.get_figheight(), note, ha="right", va="bottom",
             fontsize=7.5, color=style.INK_SECONDARY)
    if len(panels) == 1 and len(groups) > 1:
        flat[0].legend(fontsize=7.5, frameon=False, labelcolor=style.INK_SECONDARY, loc="upper left")
    fig.subplots_adjust(hspace=0.35, wspace=0.08)
    for ax in flat[:len(panels)]:
        _plain_log(ax)
    return style.save(fig, out_base, formats)
## === END: Distributions and yield === ##
