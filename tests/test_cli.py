"""CLI smoke tests: validate, tally, merge and the not-yet-implemented report."""

from metavisualize.cli import main


def test_validate(one_sample, capsys):
    sheet, _ = one_sample
    assert main(["validate", str(sheet)]) == 0
    out = capsys.readouterr().out
    assert "eggNOG-mapper 2.1" in out and "run_dbcan 5" in out


def test_tally_merge_report(one_sample, tmp_path):
    sheet, _ = one_sample
    assert main(["tally", str(sheet), "--out", str(tmp_path / "t"), "--shard", "1/1"]) == 0
    assert main(["merge", str(sheet), "--tallies", str(tmp_path / "t"), "--out", str(tmp_path / "m")]) == 0
    assert (tmp_path / "m" / "matrix_ko.tsv").is_file()
    assert main(["report", str(tmp_path / "m"), "--out", str(tmp_path / "r"), "--group-by", "basin",
                 "--min-proteins", "1", "--format", "svg"]) == 0
    assert (tmp_path / "r" / "report.html").is_file()


def test_input_error_exit(tmp_path, capsys):
    sheet = tmp_path / "bad.tsv"
    sheet.write_text("sample_id\tmetaeuk_fasta\nS1\tmissing.fas\n")
    assert main(["validate", str(sheet)]) == 1
    assert "not found" in capsys.readouterr().err
