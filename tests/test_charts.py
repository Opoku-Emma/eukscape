"""charts: the layout helpers that adapt to the data (log tick density, point labels, figure width, panel labels).
These are the parts that broke on 300 real samples, where the fixtures' small ranges looked fine."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import polars as pl  # noqa: E402

from eukscape import charts  # noqa: E402


def _log_ticks(lo: float, hi: float, width: float) -> list[float]:
    """Labelled x ticks of a log axis from lo to hi drawn width inches wide."""
    fig, ax = plt.subplots(figsize=(width, 3))
    ax.set_xscale("log")
    ax.set_xlim(lo, hi)
    charts._plain_log(ax, "x")
    ticks = [t for t in ax.xaxis.get_major_locator()() if lo <= t <= hi]
    plt.close(fig)
    return ticks


def test_log_ticks_thin_out_over_many_decades():
    # Five decades in a 3-inch panel: 1, 2, 3, 5 per decade would overlap ("0.0050.01"), so only powers of ten.
    assert _log_ticks(0.005, 60, 3.4) == [0.01, 0.1, 1, 10]
    # One decade across a wide axis keeps the dense steps.
    assert 2 in _log_ticks(1, 10, 8) and 5 in _log_ticks(1, 10, 8)


def test_point_labels_stay_inside_and_apart():
    fig, ax = plt.subplots(figsize=(3.3, 2.8))
    ax.set_xlim(-3, 105)
    ax.set_ylim(0.1, 10)
    ax.set_yscale("log")
    # The first point sits at the left edge, the next two almost on top of each other.
    charts._label_points(ax, [("K01654 neuB", 1, 3), ("K01869 leuS", 30, 2.6), ("K02313 dnaA", 32, 2.7)])
    renderer = fig.canvas.get_renderer()
    frame = ax.get_window_extent(renderer)
    boxes = [t.get_window_extent(renderer) for t in ax.texts]
    assert ax.texts[0].get_text() == "K01654 neuB" and len(boxes) >= 2
    assert all(frame.x0 <= b.x0 and b.x1 <= frame.x1 for b in boxes)
    assert not any(a.overlaps(b) for i, a in enumerate(boxes) for b in boxes[i + 1:])
    plt.close(fig)


def test_long_title_widens_figure():
    from eukscape import style

    fig, ax = style.figure(4.2, 4, "CAZyme families: prevalence and abundance", "s")
    renderer = fig.canvas.get_renderer()
    title = fig.texts[0].get_window_extent(renderer)
    assert title.x1 <= fig.bbox.x1
    plt.close(fig)


def test_panels_above_an_empty_slot_keep_x_labels(tmp_path, monkeypatch):
    groups = [f"g{i}" for i in range(6)]
    table = pl.DataFrame([(g, f"K{k}", 10.0 + k, 0.5 + k) for g in groups for k in range(5)],
                         schema=["group", "feature", "prevalence_pct", "per_1000"], orient="row")
    captured = {}
    real_save = charts.style.save

    def keep(fig, out_base, formats):
        """Record the figure's axes before saving."""
        captured["axes"] = fig.axes
        return real_save(fig, out_base, formats)

    monkeypatch.setattr(charts.style, "save", keep)
    charts.prevalence_abundance(table, groups, {g: "#2a78d6" for g in groups}, {}, "t", "s", tmp_path / "p", ("svg",))
    axes = captured["axes"]
    # 6 panels in a 4 x 2 grid: panels 3 and 4 (top row, right) have nothing beneath them.
    assert axes[2].get_xlabel() and axes[3].get_xlabel() and not axes[0].get_xlabel()


def test_many_groups_get_one_bar_panel_each(tmp_path):
    groups = [f"g{i}" for i in range(6)]
    values = pl.DataFrame([(g, f, 1.0 + i) for i, g in enumerate(groups) for f in ("K1", "K2")],
                          schema=["group", "feature", "value"], orient="row")
    paths = charts.feature_by_group(values, ["K1", "K2"], {}, groups, {g: "#2a78d6" for g in groups}, "t", "s",
                                    "per 1,000 proteins", tmp_path / "f", ("svg",), note="a note")
    text = paths[0].read_text()
    assert all(f">{g}</text>" in text for g in groups) and "a note" in text
    # Bars only: a heatmap would be an embedded image.
    assert "<image" not in text
