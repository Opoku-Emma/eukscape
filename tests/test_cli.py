"""CLI: smoke tests of each command, and input mistakes that must end in one error line, not a traceback.
Each mistake case comes from a review of what new users get wrong."""

import gzip

import pytest

from eukscape.cli import main


## === START: Commands === ##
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
## === END: Commands === ##


## === START: Input mistakes === ##
def error_line(capsys) -> str:
    """The stderr of the last command, which must be a single error line."""
    err = capsys.readouterr().err.strip()
    assert err.count("\n") == 0 and "Traceback" not in err, err
    return err


def test_missing_file_in_sheet(tmp_path, capsys):
    sheet = tmp_path / "bad.tsv"
    sheet.write_text("sample_id\tmetaeuk_fasta\nS1\tmissing.fas\n")
    assert main(["validate", str(sheet)]) == 1
    assert "not found" in capsys.readouterr().err


@pytest.mark.parametrize("content, message", [(None, "sample sheet not found"),
                                              ("sample_id\tsite\nS1\tBa\xeda\n".encode("latin-1"), "not UTF-8")])
def test_unreadable_sheet(tmp_path, capsys, content, message):
    sheet = tmp_path / "sheet.tsv"
    if content is not None:
        sheet.write_bytes(content)
    assert main(["validate", str(sheet)]) == 1
    assert message in error_line(capsys)


def test_validate_reports_damaged_gzip(one_sample, tmp_path, capsys):
    """A corrupt .gz is a 'problem:' line for that sample, and the other samples are still checked."""
    sheet, files = one_sample
    broken = tmp_path / "broken.emapper.annotations.gz"
    broken.write_bytes(gzip.compress(files["eggnog"].read_bytes())[:-30])
    sheet.write_text(sheet.read_text().replace(str(files["eggnog"]), str(broken)))
    assert main(["validate", str(sheet)]) == 1
    err = capsys.readouterr().err
    assert "problem: S1:" in err and "could not be read" in err and "Traceback" not in err


def test_run_checks_group_by_before_tallying(one_sample, tmp_path, capsys):
    sheet, _ = one_sample
    assert main(["run", str(sheet), "--out", str(tmp_path / "r"), "--group-by", "basn"]) == 1
    assert "--group-by basn: not a sample sheet column; choose from protein_group, basin" in error_line(capsys)
    assert not (tmp_path / "r" / "tallies").exists()
    assert main(["run", str(sheet), "--out", str(tmp_path / "r"), "--group-by", "protein_group"]) == 1
    assert "no protein groups given" in error_line(capsys)


@pytest.mark.parametrize("option, message", [(["--protein-groups", "nope.tsv"], "file not found"),
                                             (["--dbcan-min-tools", "0"], "must be 1 or more"),
                                             (["--jobs", "0"], "must be 1 or more")])
def test_bad_tally_options(one_sample, tmp_path, capsys, option, message):
    sheet, _ = one_sample
    assert main(["tally", str(sheet), "--out", str(tmp_path / "t"), *option]) == 1
    assert message in error_line(capsys)
## === END: Input mistakes === ##
