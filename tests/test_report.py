"""report: every grouping's tables, charts and the two report files, for few and for many samples and groups."""

import polars as pl
import pytest
from conftest import write_synthetic_merged

from eukscape.errors import InputError
from eukscape.report import build_report


def test_small_report(merged_groups, tmp_path):
    out = tmp_path / "report"
    md, page = build_report(merged_groups, out, ["basin", "protein_group"], 20, 1, ("svg",))
    for name in ("coverage", "cog_profile", "cazy_classes", "cazy_families", "top_kos", "length_distribution",
                 "exon_distribution", "heatmap_ko", "yield"):
        assert (out / "by_basin" / f"{name}.svg").is_file(), name
    # One sample per basin: prevalence would be meaningless, so it is not drawn and the report says why.
    assert not (out / "by_basin" / "prevalence_ko.svg").exists()
    # Protein groups mix inside samples: no per-sample charts.
    assert not (out / "by_protein_group" / "yield.svg").exists()
    assert (out / "by_protein_group" / "cog_profile.svg").is_file()
    assert (out / "dataset" / "features_ko.tsv").is_file()
    text = md.read_text()
    assert "## By basin" in text and "![Annotation coverage](by_basin/coverage.svg)" in text
    assert "No prevalence chart" in text
    assert "<svg" in page.read_text()
    names = pl.read_csv(out / "by_basin" / "features_cog.tsv", separator="\t")
    assert names.filter(pl.col("feature") == "K")["name"][0] == "Transcription"


def test_many_samples_and_groups(tmp_path):
    out = tmp_path / "report"
    build_report(write_synthetic_merged(tmp_path / "m"), out, ["basin"], 15, 100, ("svg", "pdf"))
    folder = out / "by_basin"
    for name in ("coverage", "cog_profile", "heatmap_ko", "prevalence_ko", "yield", "cazy_families"):
        assert (folder / f"{name}.svg").is_file() and (folder / f"{name}.pdf").is_file(), name
    # Ten basins: tables keep all ten, charts pool the smallest three into "other".
    assert pl.read_csv(folder / "coverage.tsv", separator="\t").height == 10
    assert "pooled as 'other'" in (out / "report.md").read_text()


def test_small_groups_left_out_of_charts(merged_groups, tmp_path):
    out = tmp_path / "report"
    build_report(merged_groups, out, ["protein_group"], 20, 2, ("svg",))
    # Fungi has 2 proteins; Other and (none) have 1 each, under --min-proteins 2.
    assert "Left out of the charts, under 2 proteins: Other (1), (none) (1)." in (out / "report.md").read_text()
    assert pl.read_csv(out / "by_protein_group" / "coverage.tsv", separator="\t").height == 3


def test_rerun_clears_old_charts(merged_groups, tmp_path):
    out = tmp_path / "report"
    build_report(merged_groups, out, ["basin"], 20, 1, ("svg", "png"))
    folder = out / "by_basin"
    (folder / "prevalence_ko.svg").write_text("<svg/>")  # as left by a run that drew it
    (folder / "notes.txt").write_text("mine")
    build_report(merged_groups, out, ["basin"], 20, 1, ("svg",))
    assert not (folder / "prevalence_ko.svg").exists()
    assert not list(folder.glob("*.png"))
    assert (folder / "coverage.svg").is_file() and (folder / "coverage.tsv").is_file()
    assert (folder / "notes.txt").read_text() == "mine"


def test_bad_format(merged_groups, tmp_path):
    with pytest.raises(InputError, match="--format"):
        build_report(merged_groups, tmp_path / "r", [], 20, 1, ("jpg",))
