"""report: statistics, charts and report.md / report.html from a merge directory, one folder per grouping (dataset/
for all samples, by_<column>/ per --group-by); every chart has its TSV table beside it."""

import datetime
import html
import re
from pathlib import Path

import polars as pl

from eukscape import __version__, charts, stats, style
from eukscape.errors import InputError
from eukscape.parsers.features import CAZY_CLASSES, COG_NAMES
from eukscape.tally import bin_labels

## === START: Settings === ##
FORMATS = ("svg", "pdf", "png")
KIND_TITLES = {"cog": "COG categories", "ko": "KEGG orthologs", "cazy_family": "CAZyme families",
               "cazy_class": "CAZyme classes"}
CAZY_ORDER = [*CAZY_CLASSES, "other"]
TABLE_ROWS = 10
PREVALENCE_MIN_SAMPLES = 5
# A group whose largest sample holds this share of its proteins or more gets a note: its pooled rates are
# mostly that one sample.
DOMINANT_PCT = 25
COVERAGE_SHOWN = ["group", "samples", "proteins", "pct_eggnog", "pct_cog", "pct_ko", "pct_cazy"]
## === END: Settings === ##


## === START: Labels === ##
def markdown(frame: pl.DataFrame, floatfmt: str = ".1f") -> str:
    """GitHub table: integers with thousands separators, floats to floatfmt, text as is."""
    lines = ["| " + " | ".join(frame.columns) + " |", "|" + "|".join("---" for _ in frame.columns) + "|"]
    lines += ["| " + " | ".join(_cell(v, floatfmt) for v in row) + " |" for row in frame.iter_rows()]
    return "\n".join(lines)


def _cell(value, floatfmt: str = ".1f") -> str:
    """One table cell as text."""
    if value is None:
        return ""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return str(value)
    return f"{value:,}" if isinstance(value, int) else format(value, floatfmt)


def feature_names(kind: str, ko_names: dict[str, str]) -> dict[str, str]:
    """Display name of each feature of a kind (empty where the tool gives none)."""
    if kind == "cog":
        return COG_NAMES
    if kind == "ko":
        return ko_names
    if kind == "cazy_class":
        return CAZY_CLASSES
    return {}


def labels_for(kind: str, features: list[str], ko_names: dict[str, str]) -> dict[str, str]:
    """Axis label per feature: the ID and, where known, its name."""
    names = feature_names(kind, ko_names)
    sep = "  " if kind == "cog" else " "
    return {f: f"{f}{sep}{names[f]}" if names.get(f) else f for f in features}


def _with_names(table: pl.DataFrame, kind: str, ko_names: dict[str, str]) -> pl.DataFrame:
    """The table with a name column after feature."""
    names = feature_names(kind, ko_names)
    name = pl.col("feature").replace_strict(names, default="", return_dtype=pl.String) if names else pl.lit("")
    named = table.with_columns(name.alias("name"))
    return named.select("group", "feature", "name", *[c for c in table.columns if c not in ("group", "feature")])


def _ordered(frame: pl.DataFrame, order: list[str]) -> pl.DataFrame:
    """Rows in group order."""
    rank = {g: i for i, g in enumerate(order)}
    return frame.sort(pl.col("group").replace_strict(rank, default=len(rank), return_dtype=pl.Int64))
## === END: Labels === ##


## === START: One grouping === ##
def _wide(table: pl.DataFrame, features: list[str], groups: list[str], labels: dict[str, str]) -> pl.DataFrame:
    """feature x group table of per_1000 for the report text."""
    rows = []
    for f in features:
        values = {g: v for g, v in table.filter(pl.col("feature") == f).select("group", "per_1000").iter_rows()}
        rows.append({"feature": charts.short(labels.get(f, f), 40), **{g: values.get(g, 0.0) for g in groups}})
    return pl.DataFrame(rows)


def _clear(out: Path) -> None:
    """Create a grouping folder, or empty it of the charts and tables an earlier report wrote."""
    out.mkdir(parents=True, exist_ok=True)
    # A chart that is not drawn this time (too few samples, another --format) would otherwise survive from an
    # earlier run and look current. Only files of the kinds report writes go; anything else is left alone.
    for path in out.iterdir():
        if path.is_file() and path.suffix in {".tsv", *(f".{fmt}" for fmt in FORMATS)}:
            path.unlink()


def _dominance(grouped: pl.DataFrame, order: list[str]) -> list[str]:
    """A note naming groups where one sample holds at least DOMINANT_PCT % of the proteins, if any."""
    shares = (grouped.filter((pl.col("kind") == "stat") & (pl.col("feature") == "proteins"))
              .group_by("group").agg((100 * pl.col("value").max() / pl.col("value").sum()).alias("pct"),
                                     pl.len().alias("samples")))
    found = {g: p for g, p, n in shares.select("group", "pct", "samples").iter_rows() if n > 1 and p >= DOMINANT_PCT}
    if not found:
        return []
    listed = ", ".join(f"{g} {found[g]:.0f}%" for g in order if g in found)
    return [f"Rates per group are pooled, so large samples weigh more. In some groups one sample holds a large "
            f"share of the proteins ({listed}), and that sample largely sets the group's rates; the per-sample "
            "median (rate_median in features_*.tsv) is less affected."]


def _grouping(long, samples, group_by, out: Path, ko_names, bins, top, min_proteins, formats) -> list[tuple]:
    """Write one grouping's tables and charts; return its report blocks."""
    grouped = stats.assign_groups(long, samples, group_by)
    order = stats.group_order(grouped)
    sizes = stats.group_sizes(grouped)
    _clear(out)

    # Tables: every group.
    coverage = _ordered(stats.coverage(grouped), order)
    coverage.write_csv(out / "coverage.tsv", separator="\t")
    features = {k: stats.feature_table(grouped, k, min_proteins) for k in stats.FEATURE_KINDS}
    for kind, table in features.items():
        named = _with_names(table, kind, ko_names)
        named.write_csv(out / f"features_{kind}.tsv", separator="\t")
        top_set = set(stats.top_features(table, "per_1000", top)) | set(stats.top_features(table, "prevalence_pct",
                                                                                             top))
        named.filter(pl.col("feature").is_in(sorted(top_set))).write_csv(out / f"top_{kind}.tsv", separator="\t")
    summary = _ordered(stats.length_exon_summary(grouped), order)
    summary.write_csv(out / "length_exon_summary.tsv", separator="\t")
    length_bins = stats.bins(grouped, "length_bin", bins["length_bin"])
    exon_bins = stats.bins(grouped, "exon_bin", bins["exon_bin"])
    length_bins.write_csv(out / "length_bins.tsv", separator="\t")
    exon_bins.write_csv(out / "exon_bins.tsv", separator="\t")

    # Charts: groups under min_proteins proteins are left out (their rates are noise and would set the colour
    # scale); then at most MAX_GROUPS groups, the smallest pooled as "other". The TSV tables keep every group.
    notes = []
    if group_by not in (None, "protein_group"):
        notes += _dominance(grouped, order)
    small = [g for g in order if sizes[g][1] < min_proteins]
    if small and len(small) < len(order):
        notes.append(f"Left out of the charts, under {min_proteins:,} proteins: "
                     + ", ".join(f"{g} ({sizes[g][1]:,})" for g in small) + ".")
    else:
        small = []
    if len(order) - len(small) > charts.MAX_GROUPS:
        keep = [g for g in order if g not in stats.NEUTRAL_GROUPS and g not in small][:charts.MAX_GROUPS - 1]
        notes.append(f"Charts show the {len(keep)} largest groups; the other "
                     f"{len(order) - len(small) - len(keep)} are pooled as 'other'.")
    else:
        keep = None
    if small or keep:
        grouped = grouped.filter(~pl.col("group").is_in(small))
        if keep:
            grouped = stats.pool_groups(grouped, keep)
        order = stats.group_order(grouped)
        coverage = _ordered(stats.coverage(grouped), order)
        features = {k: stats.feature_table(grouped, k, min_proteins) for k in stats.FEATURE_KINDS}
        length_bins = stats.bins(grouped, "length_bin", bins["length_bin"])
        exon_bins = stats.bins(grouped, "exon_bin", bins["exon_bin"])
    colors = style.group_colors(order)
    where = "all samples" if group_by is None else f"by {group_by.replace('_', ' ')}"
    sample_level = group_by != "protein_group"

    title = "All samples" if group_by is None else f"By {group_by.replace('_', ' ')}"
    groups_text = "; ".join(f"{g} ({n:,} samples, {p:,} proteins)" for g, (n, p) in
                            sorted(sizes.items(), key=lambda kv: -kv[1][1])[:12])
    blocks = [("h2", title), ("p", f"{len(sizes)} group(s): {groups_text}" + (" ..." if len(sizes) > 12 else ""))]
    blocks += [("p", n) for n in notes]

    def chart(paths, caption):
        """Add a chart block when the chart was drawn."""
        if paths:
            blocks.append(("chart", paths, caption))

    blocks += [("h3", "Annotation coverage"), ("table", coverage.select(COVERAGE_SHOWN))]
    chart(charts.coverage_bars(coverage, order, colors, f"Share of proteins with each annotation, {where}; "
                               "samples without that input left out", out / "coverage", formats),
          "Annotation coverage")

    blocks += [("h3", "Protein length and exons"), ("table", summary)]
    chart(charts.bin_distribution(length_bins, bins["length_bin"], order, "Protein length",
                                  f"Share of proteins per length bin, {where}", "length (aa)",
                                  out / "length_distribution", formats), "Protein length")
    chart(charts.bin_distribution(exon_bins, bins["exon_bin"], order, "Exons per protein",
                                  f"Share of proteins per exon-count bin, {where}", "exons",
                                  out / "exon_distribution", formats), "Exons per protein")

    cog = features["cog"]
    if cog.height:
        blocks.append(("h3", "COG categories"))
        # Sort by the largest group that has eggNOG results.
        reference = next(g for g in order if g in set(cog["group"]))
        first = {f: v for f, v in cog.filter(pl.col("group") == reference).select("feature", "pct_of_annotated")
                 .iter_rows()}
        letters = sorted(set(cog["feature"]) - {"S"}, key=lambda f: (-(first.get(f) or 0), f))
        s_share = {g: v for g, f, v in cog.select("group", "feature", "pct_of_annotated").iter_rows() if f == "S"}
        shown = [f"{charts.short(g, 20)} {s_share[g]:.0f}%" for g in order if s_share.get(g) is not None]
        # S (function unknown) is a quarter or more everywhere and would squash the axis.
        note = "Not drawn, S (function unknown): " + ", ".join(shown) if shown else None
        chart(charts.feature_by_group(cog.select("group", "feature", pl.col("pct_of_annotated").alias("value")),
                                      letters, labels_for("cog", letters, ko_names), order, colors,
                                      "COG categories", f"Share of COG-assigned proteins (a protein can have "
                                      f"several), {where}; sorted by {charts.short(reference, 30)}",
                                      "% of COG-assigned proteins", out / "cog_profile", formats, note),
              "COG categories")

    for kind, heading in (("cazy_family", "CAZymes"), ("ko", "KEGG orthologs")):
        table = features[kind]
        if table.height == 0:
            continue
        top_by_rate = stats.top_features(table, "per_1000", top)
        labels = labels_for(kind, top_by_rate, ko_names)
        blocks += [("h3", heading), ("p", f"Top {TABLE_ROWS} by proteins per 1,000 (any group):"),
                   ("table", _wide(table, top_by_rate[:TABLE_ROWS], order, labels))]
        if kind == "cazy_family" and features["cazy_class"].height:
            classes = features["cazy_class"]
            present = [c for c in CAZY_ORDER if c in set(classes["feature"])]
            chart(charts.feature_by_group(classes.select("group", "feature", pl.col("per_1000").alias("value")),
                                          present, labels_for("cazy_class", present, ko_names), order, colors,
                                          "CAZyme classes", f"Proteins with a family of the class per 1,000 "
                                          f"proteins, {where}", "per 1,000 proteins", out / "cazy_classes", formats),
                  "CAZyme classes")
        name = "cazy_families" if kind == "cazy_family" else "top_kos"
        chart(charts.feature_by_group(table.select("group", "feature", pl.col("per_1000").alias("value")),
                                      top_by_rate, labels, order, colors, f"Top {KIND_TITLES[kind]}",
                                      f"Top {len(top_by_rate)} by proteins per 1,000 proteins in any group, {where}",
                                      "per 1,000 proteins", out / name, formats), f"Top {KIND_TITLES[kind]}")
        if sample_level and samples.height <= charts.GROUPS_ONLY_ABOVE_SAMPLES:
            eligible, rates = stats.sample_rates(grouped, kind, top_by_rate)
            # Same rule as the rate spread: below --min-proteins one protein moves a sample's rate by 10 or more.
            eligible = eligible.filter(pl.col("proteins") >= min_proteins)
            rank = {g: i for i, g in enumerate(order)}
            ordered = sorted(eligible.iter_rows(), key=lambda r: (rank[r[1]], -r[2], r[0]))
            chart(charts.sample_heatmap(rates, [r[0] for r in ordered], {r[0]: r[1] for r in ordered},
                                        top_by_rate, labels, [g for g in order if g in set(eligible["group"])],
                                        colors, f"{KIND_TITLES[kind]} per sample",
                                        f"Proteins per 1,000 in each sample with at least {min_proteins:,} proteins, "
                                        f"top {len(top_by_rate)} features, {where}", out / f"heatmap_{kind}",
                                        formats),
                  f"{KIND_TITLES[kind]} per sample")
        # Prevalence is only informative across several samples: with one or two, every feature sits at 50-100 %.
        counts = dict(table.select("group", "samples_with_input").unique().iter_rows())
        enough = [g for g in order if counts.get(g, 0) >= PREVALENCE_MIN_SAMPLES]
        if enough:
            all_labels = labels_for(kind, table["feature"].unique().to_list(), ko_names)
            chart(charts.prevalence_abundance(table, enough, colors, all_labels, f"{KIND_TITLES[kind]}: prevalence "
                                              "and abundance", f"Each dot is one feature; {where}",
                                              out / f"prevalence_{kind}", formats),
                  f"{KIND_TITLES[kind]} prevalence")
        else:
            blocks.append(("p", f"No prevalence chart: it needs at least {PREVALENCE_MIN_SAMPLES} samples with "
                                "the input in a group."))

    if sample_level:
        membership = grouped.filter((pl.col("kind") == "stat") & (pl.col("feature") == "proteins")) \
            .select("sample_id", "group")
        points = samples.select("sample_id", pl.col("proteins").cast(pl.Float64),
                                (pl.col("input_bp").cast(pl.Float64) / 1e6).alias("input_mb")) \
            .join(membership, on="sample_id", how="inner").drop_nulls()
        paths = charts.yield_scatter(points, [g for g in order if g in set(points["group"])], colors,
                                     f"One dot per sample, {where}", out / "yield", formats)
        if paths:
            blocks.append(("h3", "Yield"))
        chart(paths, "Proteins per sample against input")

    tables = sorted(p.name for p in out.glob("*.tsv"))
    blocks.append(("p", f"Tables in {out.name}/: " + ", ".join(tables)))
    return blocks
## === END: One grouping === ##


## === START: Writing === ##
def _folder(group_by: str | None) -> str:
    """Output folder name of a grouping."""
    return "dataset" if group_by is None else "by_" + re.sub(r"[^A-Za-z0-9._-]+", "_", group_by)


def _pick(paths: list[Path], fmt: str) -> Path | None:
    """The path with the given extension."""
    return next((p for p in paths if p.suffix == f".{fmt}"), None)


def write_markdown(path: Path, blocks: list[tuple]) -> None:
    """report.md: headings, text, tables and image links relative to the report."""
    lines = []
    for block in blocks:
        kind = block[0]
        if kind in ("h1", "h2", "h3"):
            lines += ["#" * int(kind[1]) + " " + block[1], ""]
        elif kind == "p":
            lines += [block[1], ""]
        elif kind == "table":
            lines += [markdown(block[1], ".2f"), ""]
        elif kind == "chart":
            target = _pick(block[1], "svg") or _pick(block[1], "png") or block[1][0]
            lines += [f"![{block[2]}]({target.relative_to(path.parent)})", ""]
    path.write_text("\n".join(lines))


def _html_table(frame: pl.DataFrame) -> str:
    """An HTML table, numbers right-aligned."""
    head = "".join(f"<th>{html.escape(c)}</th>" for c in frame.columns)
    body = "".join("<tr>" + "".join(
        f"<td class='num'>{_cell(v, '.2f')}</td>" if isinstance(v, (int, float)) and not isinstance(v, bool)
        else f"<td>{html.escape(_cell(v))}</td>" for v in row) + "</tr>" for row in frame.iter_rows())
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


CSS = """
body { font-family: system-ui, -apple-system, "Segoe UI", sans-serif; color: #0b0b0b; background: #ffffff;
       max-width: 1100px; margin: 2rem auto; padding: 0 16px; line-height: 1.45; }
h1 { font-size: 1.6rem; } h2 { margin-top: 2.5rem; border-bottom: 1px solid #e1e0d9; padding-bottom: .3rem; }
h3 { margin-top: 1.8rem; } p { color: #52514e; }
table { border-collapse: collapse; font-size: .85rem; margin: .5rem 0 1rem; display: block; overflow-x: auto; }
th, td { padding: .25rem .6rem; border-bottom: 1px solid #e1e0d9; text-align: left; white-space: nowrap; }
td.num { text-align: right; font-variant-numeric: tabular-nums; }
figure { margin: 1rem 0 1.5rem; } figure svg, figure img { max-width: 100%; height: auto; }
figcaption { font-size: .8rem; color: #898781; }
"""


def write_html(path: Path, blocks: list[tuple]) -> None:
    """report.html: one self-contained page with the SVG charts inlined."""
    parts = []
    for block in blocks:
        kind = block[0]
        if kind in ("h1", "h2", "h3"):
            parts.append(f"<{kind}>{html.escape(block[1])}</{kind}>")
        elif kind == "p":
            parts.append(f"<p>{html.escape(block[1])}</p>")
        elif kind == "table":
            parts.append(_html_table(block[1]))
        elif kind == "chart":
            svg = _pick(block[1], "svg")
            if svg is not None:
                # Drop the XML prolog and DOCTYPE so the SVG can sit inside the HTML body.
                body = re.sub(r"^.*?(?=<svg)", "", svg.read_text(), flags=re.S)
            else:
                target = html.escape(str(block[1][0].relative_to(path.parent)))
                body = f"<a href='{target}'>{html.escape(block[2])}</a>"
            parts.append(f"<figure>{body}<figcaption>{html.escape(block[2])}</figcaption></figure>")
    path.write_text("<!doctype html><html lang='en'><head><meta charset='utf-8'>"
                    "<meta name='viewport' content='width=device-width, initial-scale=1'>"
                    f"<title>eukscape report</title><style>{CSS}</style></head><body>"
                    + "\n".join(parts) + "</body></html>\n")


def build_report(merged_dir: Path, out_dir: Path, group_by: list[str], top: int, min_proteins: int,
                 formats: tuple[str, ...]) -> list[Path]:
    """Write every grouping's tables and charts, then report.md and report.html; returns the two report paths."""
    unknown = [f for f in formats if f not in FORMATS]
    if unknown:
        raise InputError(f"--format: {', '.join(unknown)} not supported; choose from {', '.join(FORMATS)}")
    merged_dir, out_dir = Path(merged_dir), Path(out_dir)
    long, samples, info = stats.load(merged_dir)
    bins = {"length_bin": bin_labels(tuple(info["config"]["length_edges"])),
            "exon_bin": bin_labels(tuple(info["config"]["exon_edges"]))}
    ko_path = merged_dir / "ko_names.tsv"
    ko_names = dict(pl.read_csv(ko_path, separator="\t", infer_schema=False).select("ko", "name").iter_rows()) \
        if ko_path.is_file() else {}
    missing = len(info.get("missing", []))
    blocks = [
        ("h1", "eukscape report"),
        ("p", f"Generated {datetime.date.today().isoformat()} by eukscape {__version__} from {merged_dir}."),
        ("p", f"{info['samples_merged']:,} samples" + (f" ({missing:,} in the sheet had no tally)" if missing
                                                     else "") + f", {info['proteins']:,} predicted proteins. "
         "Inputs detected: " + ", ".join(f"{k} ({v:,} samples)" for k, v in sorted(info["formats"].items())) + "."),
        ("p", "Rates are proteins with the feature per 1,000 proteins of the group, pooled over the samples that had "
              "that input; prevalence is the share of those samples with at least one such protein. Spread of "
              f"per-sample rates (in the features_*.tsv tables) uses samples with at least {min_proteins:,} "
              "proteins in the group. Length bins: " + ", ".join(bins["length_bin"]) + " aa; exon bins: "
         + ", ".join(bins["exon_bin"]) + "."),
    ]
    for group_by_value in [None, *dict.fromkeys(group_by)]:
        blocks += _grouping(long, samples, group_by_value, out_dir / _folder(group_by_value), ko_names, bins, top,
                            min_proteins, formats)
    write_markdown(out_dir / "report.md", blocks)
    write_html(out_dir / "report.html", blocks)
    return [out_dir / "report.md", out_dir / "report.html"]
## === END: Writing === ##
