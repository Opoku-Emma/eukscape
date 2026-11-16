"""One figure style for every chart: matplotlib settings, colour tokens, an 8-slot group palette and SVG + PDF saving.
Colours are generic; groups take the 8 categorical slots in order."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

## === START: Matplotlib settings === ##
# TrueType fonts keep PDF labels copyable; SVG text stays text.
matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["ps.fonttype"] = 42
matplotlib.rcParams["svg.fonttype"] = "none"
# Generic fallback: an SVG viewer without DejaVu Sans otherwise substitutes a serif font.
matplotlib.rcParams["font.family"] = ["DejaVu Sans", "sans-serif"]
FIGURE_FORMATS = ("svg", "pdf")
BACKGROUND = "white"
## === END: Matplotlib settings === ##

## === START: Colour tokens === ##
INK_PRIMARY = "#0b0b0b"
INK_SECONDARY = "#52514e"
INK_MUTED = "#898781"
GRID_COLOR = "#e1e0d9"
# Categorical slots in fixed order (validated for colour-vision separation in the source project).
CATEGORICAL = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#6250d6", "#008300", "#e34948"]
OTHER_COLOR = "#a9a7a0"
# One neutral hue, light to dark, for ordered classes (length and exon bins).
NEUTRAL_RAMP = ["#e4e3de", "#c9c7bf", "#a9a7a0", "#898781", "#6b6964", "#4a4945"]
SINGLE_SERIES_COLOR = CATEGORICAL[0]


def group_colors(groups: list[str], other: str = "other") -> dict[str, str]:
    """Colour per group in the given order; "other" is grey. Callers pool groups beyond the palette first."""
    colors, slots = {}, iter(CATEGORICAL)
    for group in groups:
        colors[group] = OTHER_COLOR if group == other else next(slots, OTHER_COLOR)
    return colors


def ramp(n: int) -> list[str]:
    """n ordered shades from NEUTRAL_RAMP, light to dark (n <= 6)."""
    if n > len(NEUTRAL_RAMP):
        raise ValueError(f"at most {len(NEUTRAL_RAMP)} ordered classes")
    step = (len(NEUTRAL_RAMP) - 1) / max(1, n - 1)
    return [NEUTRAL_RAMP[round(i * step)] for i in range(n)]
## === END: Colour tokens === ##


## === START: Figure helpers === ##
def header(fig, title: str, subtitle: str, top: float = 0.95) -> None:
    """Bold title and a one-line grey subtitle, left-aligned."""
    fig.text(0.02, top, title, fontsize=14, fontweight="bold", color=INK_PRIMARY, va="bottom")
    fig.text(0.02, top - 0.012, subtitle, fontsize=9.5, color=INK_SECONDARY, va="top")


def single_chart(size, title: str, subtitle: str, **margins):
    """(fig, ax) for a one-chart file: the shared header, then one axes placed by subplots_adjust margins."""
    fig, ax = plt.subplots(figsize=size)
    header(fig, title, subtitle, top=0.93)
    fig.subplots_adjust(**margins)
    return fig, ax


def tidy(ax, grid_axis: str = "x") -> None:
    """Recessive axes: no top/right spines, light grid on the value axis, muted ticks."""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID_COLOR)
    if grid_axis:
        ax.grid(axis=grid_axis, color=GRID_COLOR, linewidth=0.6)
        ax.set_axisbelow(True)
    ax.tick_params(colors=INK_MUTED, labelcolor=INK_SECONDARY, labelsize=8.5, length=3)


def save(fig, out_base: Path, formats: tuple[str, ...] = FIGURE_FORMATS) -> list[Path]:
    """Write out_base.<fmt> for each format on the shared background, close the figure, return the paths."""
    out_base = Path(out_base)
    out_base.parent.mkdir(parents=True, exist_ok=True)
    written = []
    for fmt in formats:
        path = out_base.with_name(f"{out_base.name}.{fmt}")
        fig.savefig(path, facecolor=BACKGROUND)
        written.append(path)
    plt.close(fig)
    return written
## === END: Figure helpers === ##
