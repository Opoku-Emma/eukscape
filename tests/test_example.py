"""examples/data: the shipped example study goes through sheet, validate and run as the docs say it does.
It is the first thing a new user runs, so a change that breaks it must fail here."""

import csv
from pathlib import Path

import pytest

from eukscape.cli import main

## === START: Example study === ##
DATA = Path(__file__).resolve().parents[1] / "examples" / "data"


@pytest.mark.skipif(not (DATA / "metadata.tsv").is_file(), reason="examples/data not generated")
def test_example_study(tmp_path, capsys):
    runs = str(DATA / "runs")
    sheet = tmp_path / "samples.tsv"
    assert main(["sheet", str(DATA / "metadata.tsv"), "--out", str(sheet), "--metaeuk", runs, "--eggnog", runs,
                 "--dbcan", runs]) == 0
    rows = list(csv.DictReader(sheet.open(), delimiter="\t"))
    assert len(rows) == 100 and all(r["metaeuk_fasta"] and r["eggnog"] for r in rows)
    # EX090 has no run_dbcan output: left blank (not run), never an empty file.
    assert [r["sample_id"] for r in rows if not r["dbcan"]] == ["EX090"]
    assert main(["validate", str(sheet)]) == 0
    assert main(["run", str(sheet), "--out", str(tmp_path / "results"), "--group-by", "habitat",
                 "--format", "svg"]) == 0
    report = tmp_path / "results" / "report"
    assert (report / "report.html").is_file()
    for chart in ("coverage", "yield", "cog_profile", "top_kos", "cazy_families", "prevalence_ko"):
        assert (report / "by_habitat" / f"{chart}.svg").is_file(), chart
    capsys.readouterr()
## === END: Example study === ##
