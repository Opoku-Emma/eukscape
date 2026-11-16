"""tally: exact counts for the fixture sample, protein groups, wrong-pairing checks and resumability."""

import os

import pytest
from conftest import header, write_sample, write_sheet

from metavisualize.errors import InputError
from metavisualize.sheet import read_sheet
from metavisualize.tally import ALL, NO_GROUP, TallyConfig, bin_labels, run_tally, tally_sample


def rows(tally, group=ALL):
    """{(kind, feature): value} for one protein group."""
    part = tally.filter(tally["protein_group"] == group)
    return {(k, f): v for k, f, v in part.select("kind", "feature", "value").iter_rows()}


def test_bin_labels():
    assert bin_labels((100, 300, 1000)) == ["<100", "100-299", "300-999", ">=1000"]
    assert bin_labels((2, 4, 10)) == ["1", "2-3", "4-9", ">=10"]
    with pytest.raises(InputError):
        bin_labels((300, 100))


def test_counts(one_sample):
    sheet, _ = one_sample
    tally, info = tally_sample(read_sheet(sheet)[0], TallyConfig())
    got = rows(tally)
    expected = {
        ("stat", "proteins"): 4, ("stat", "with_eggnog"): 3, ("stat", "with_cog"): 2, ("stat", "with_ko"): 2,
        ("stat", "with_cazy"): 2, ("stat", "length_sum"): 1549, ("stat", "length_min"): 99,
        ("stat", "length_max"): 1000, ("stat", "exons_counted"): 4, ("stat", "exons_sum"): 17,
        ("stat", "exons_min"): 1, ("stat", "exons_max"): 10, ("stat", "input_bp"): 2_000_000,
        ("cog", "K"): 1, ("cog", "L"): 1, ("cog", "S"): 1,
        ("ko", "K00001"): 2, ("ko", "K00002"): 1,
        ("ko_name", "K00001:adhA"): 1, ("ko_name", "K00001:adhB"): 1, ("ko_name", "K00002:adhA"): 1,
        ("cazy_family", "GH5"): 1, ("cazy_family", "CBM1"): 1, ("cazy_family", "GT2"): 1,
        ("cazy_class", "GH"): 1, ("cazy_class", "CBM"): 1, ("cazy_class", "GT"): 1,
        ("length_bin", "<100"): 1, ("length_bin", "100-299"): 1, ("length_bin", "300-999"): 1,
        ("length_bin", ">=1000"): 1,
        ("exon_bin", "1"): 1, ("exon_bin", "2-3"): 1, ("exon_bin", "4-9"): 1, ("exon_bin", ">=10"): 1,
    }
    assert got == expected
    assert info["formats"] == {"eggnog": "2.1", "dbcan": "5"}
    assert info["dbcan_ids_restored"] == 2  # P1 and P3, cut to 80 characters by run_dbcan 5
    assert set(tally["protein_group"].unique()) == {ALL}


def test_protein_groups(one_sample, tmp_path):
    _, files = one_sample
    groups = tmp_path / "groups.tsv"
    groups.write_text("protein_id\tgroup\n" + "".join(f"{header(t)}\t{g}\n" for t, g in
                                                       (("P1", "Fungi"), ("P2", "Fungi"), ("P3", "Other"))))
    sheet = write_sheet(tmp_path / "grouped.tsv", [{"sample_id": "S1", **{k: str(v) for k, v in files.items()},
                                                    "protein_groups": str(groups)}])
    tally, _ = tally_sample(read_sheet(sheet)[0], TallyConfig())
    fungi, other, none = rows(tally, "Fungi"), rows(tally, "Other"), rows(tally, NO_GROUP)
    assert fungi[("stat", "proteins")] == 2 and fungi[("cog", "K")] == 1 and ("cog", "S") not in fungi
    assert other[("cog", "S")] == 1 and other[("cazy_family", "GT2")] == 1
    assert none[("stat", "proteins")] == 1  # P4 is not in the groups table
    # KO names are dataset-wide, so they are only counted for all proteins.
    assert not any(k == "ko_name" for k, _ in fungi)


def test_wrong_pairing(tmp_path):
    a = write_sample(tmp_path, "A", ["P1"])
    b = write_sample(tmp_path, "B", ["P1", "P3"])
    sheet = write_sheet(tmp_path / "s.tsv", [{"sample_id": "A", "metaeuk_fasta": a["metaeuk_fasta"],
                                              "eggnog": b["eggnog"]}])
    with pytest.raises(InputError, match="not in"):
        tally_sample(read_sheet(sheet)[0], TallyConfig())


def test_wrong_dbcan_pairing(tmp_path):
    a = write_sample(tmp_path, "A", ["P1"])
    b = write_sample(tmp_path, "B", ["P1", "P3"])
    sheet = write_sheet(tmp_path / "s.tsv", [{"sample_id": "A", "metaeuk_fasta": a["metaeuk_fasta"],
                                              "dbcan": b["dbcan"]}])
    with pytest.raises(InputError, match="80-character"):
        tally_sample(read_sheet(sheet)[0], TallyConfig())


def test_missing_input_leaves_rows_out(tmp_path):
    files = write_sample(tmp_path, "A", ["P1", "P2"])
    sheet = write_sheet(tmp_path / "s.tsv", [{"sample_id": "A", "metaeuk_fasta": files["metaeuk_fasta"]}])
    got = rows(tally_sample(read_sheet(sheet)[0], TallyConfig())[0])
    assert ("stat", "with_eggnog") not in got and ("stat", "with_cazy") not in got
    assert ("stat", "input_bp") not in got


def test_skip_and_redo(one_sample, tmp_path, capsys):
    sheet, files = one_sample
    samples, out = read_sheet(sheet), tmp_path / "tallies"
    assert run_tally(samples, out, TallyConfig()) == []
    run_tally(samples, out, TallyConfig())
    assert "skipped" in capsys.readouterr().out.splitlines()[-1]
    stat = files["eggnog"].stat()
    os.utime(files["eggnog"], ns=(stat.st_atime_ns, stat.st_mtime_ns + 10**9))
    run_tally(samples, out, TallyConfig())
    assert "skipped" not in capsys.readouterr().out
