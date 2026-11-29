"""One figure style for every chart: matplotlib settings, colour tokens, group / ordinal / sequential palettes and
SVG + PDF saving. Palette: the dataviz skill's validated reference instance (light mode; these are print figures)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

## === START: Matplotlib settings === ##
# TrueType fonts keep PDF labels copyable; SVG text stays text.
matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["ps.fonttype"] = 42
matplotlib.rcParams["svg.fonttype"] = "none"
# Generic fallback: an SVG viewer without DejaVu Sans otherwise substitutes a serif font.
matplotlib.rcParams["font.family"] = ["DejaVu Sans", "sans-serif"]
FIGURE_FORMATS = ("svg", "pdf")
# Resolution of PNG files and of the rasterised layers inside SVG and PDF (dense scatter plots).
SAVE_DPI = 200
BACKGROUND = "white"
## === END: Matplotlib settings === ##

## === START: Colour tokens === ##
INK_PRIMARY = "#0b0b0b"
INK_SECONDARY = "#52514e"
INK_MUTED = "#898781"
GRID_COLOR = "#e1e0d9"
BASELINE_COLOR = "#c3c2b7"
# Categorical slots in the validated order: the order is the colour-vision safety mechanism, never reorder or cycle.
CATEGORICAL = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
# Only the first three slots stay distinct for every pair, which scatter plots need (all points can neighbour).
SCATTER_MAX = 3
OTHER_COLOR = "#a9a7a0"
BACKGROUND_POINTS = "#e1e0d9"
# Blue, light to dark: the full range for heatmaps; from step 250 on for ordinal classes (2:1 against white).
BLUE_RAMP = ["#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7", "#3987e5", "#2a78d6", "#256abf",
             "#1c5cab", "#184f95", "#104281", "#0d366b"]
ORDINAL_START = 3
# Fills on which a label reads better in near-black than white (light steps and yellow).
DARK_LABEL_FILLS = {"#eda100", *BLUE_RAMP[:6]}


def group_colors(groups: list[str], neutral: tuple[str, ...] = ("other", "(no value)", "(none)")) -> dict[str, str]:
    """Colour per group in slot order; neutral groups grey. More than 8 named groups must be pooled first."""
    named = [g for g in groups if g not in neutral]
    if len(named) > len(CATEGORICAL):
        raise ValueError(f"{len(named)} groups; pool the smallest into 'other' first")
    slots = dict(zip(named, CATEGORICAL))
    return {g: slots.get(g, OTHER_COLOR) for g in groups}


def ordinal(n: int) -> list[str]:
    """n ordered blue shades for ordered classes (bins), light to dark."""
    steps = BLUE_RAMP[ORDINAL_START:]
    if n > len(steps):
        raise ValueError(f"at most {len(steps)} ordered classes")
    if n == 1:
        return [steps[len(steps) // 2]]
    return [steps[round(i * (len(steps) - 1) / (n - 1))] for i in range(n)]


def sequential():
    """Colormap for magnitudes (heatmaps): one hue, near-white to dark blue."""
    return LinearSegmentedColormap.from_list("eukscape_blue", BLUE_RAMP)


def label_ink(fill: str) -> str:
    """Ink for a label printed inside a fill."""
    return INK_PRIMARY if fill in DARK_LABEL_FILLS else "white"
## === END: Colour tokens === ##


## === START: Figure helpers === ##
def figure(width: float, height: float, title: str, subtitle: str, left: float = 0.8, right: float = 0.3,
           top: float = 0.95, bottom: float = 0.6, **subplots):
    """(fig, axes) with margins in inches, under a bold title and one grey subtitle line, left-aligned; the figure
    is widened when the title or subtitle would not fit (a one-panel chart with a long title)."""
    fig, axes = plt.subplots(figsize=(width, height), **subplots)
    texts = [fig.text(0, 1 - 0.32 / height, title, fontsize=13, fontweight="bold", color=INK_PRIMARY, va="bottom"),
             fig.text(0, 1 - 0.4 / height, subtitle, fontsize=9, color=INK_SECONDARY, va="top")]
    renderer = fig.canvas.get_renderer()
    needed = max(t.get_window_extent(renderer).width for t in texts) / fig.dpi + 0.3
    if needed > width:
        width = needed
        fig.set_size_inches(width, height)
    for text in texts:
        text.set_x(0.12 / width)
    fig.subplots_adjust(left=left / width, right=1 - right / width, top=1 - top / height, bottom=bottom / height)
    return fig, axes


def tidy(ax, grid_axis: str = "x") -> None:
    """Recessive axes: no top/right spines, solid hairline grid on the value axis, muted ticks."""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(BASELINE_COLOR)
        ax.spines[side].set_linewidth(0.8)
    if grid_axis:
        ax.grid(axis=grid_axis, color=GRID_COLOR, linewidth=0.6)
        ax.set_axisbelow(True)
    ax.tick_params(which="both", colors=INK_MUTED, labelcolor=INK_SECONDARY, labelsize=8)
    ax.tick_params(which="major", length=3)
    ax.tick_params(which="minor", length=1.5)


def save(fig, out_base: Path, formats: tuple[str, ...] = FIGURE_FORMATS) -> list[Path]:
    """Write out_base.<fmt> for each format on the shared background, close the figure, return the paths."""
    out_base = Path(out_base)
    out_base.parent.mkdir(parents=True, exist_ok=True)
    written = []
    for fmt in formats:
        path = out_base.with_name(f"{out_base.name}.{fmt}")
        fig.savefig(path, facecolor=BACKGROUND, dpi=SAVE_DPI)
        written.append(path)
    plt.close(fig)
    return written
## === END: Figure helpers === ##
