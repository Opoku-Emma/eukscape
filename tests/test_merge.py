"""merge: tallies of split samples combine to the tally of the whole; output files and missing-input handling."""

import json

import polars as pl
import pytest
from conftest import write_sample, write_sheet

from eukscape.errors import InputError
from eukscape.merge import combine, run_merge
from eukscape.sheet import read_sheet
from eukscape.tally import TallyConfig, run_tally, tally_sample


def test_split_equals_whole(tmp_path):
    """Exactness: P1-P2 and P3-P4 tallied apart, then combined, equal all four tallied together."""
    whole = write_sample(tmp_path, "W", ["P1", "P2", "P3", "P4"])
    a = write_sample(tmp_path, "A", ["P1", "P2"])
    b = write_sample(tmp_path, "B", ["P3", "P4"])
    sheet = write_sheet(tmp_path / "s.tsv", [{"sample_id": s, **{k: str(v) for k, v in f.items()}}
                                             for s, f in (("W", whole), ("A", a), ("B", b))])
    samples = {s.sample_id: s for s in read_sheet(sheet)}
    parts = pl.concat([tally_sample(samples[s], TallyConfig())[0] for s in ("A", "B")])
    expected = tally_sample(samples["W"], TallyConfig())[0].drop("sample_id").sort("protein_group", "kind",
                                                                                     "feature")
    assert combine(parts).select(expected.columns).equals(expected)


@pytest.fixture
def merged(tmp_path):
    """Merge of S1 (all inputs) and S2 (FASTA only)."""
    s1 = write_sample(tmp_path, "S1", ["P1", "P2", "P3", "P4"])
    s2 = write_sample(tmp_path, "S_2", ["P1", "P2"])
    sheet = write_sheet(tmp_path / "s.tsv", [
        {"sample_id": "S1", **{k: str(v) for k, v in s1.items()}, "input_bp": "2000000", "basin": "Atlantic"},
        {"sample_id": "S_2", "metaeuk_fasta": str(s2["metaeuk_fasta"]), "basin": "Pacific"}])
    samples = read_sheet(sheet)
    run_tally(samples, tmp_path / "tallies", TallyConfig())
    info = run_merge(samples, tmp_path / "tallies", tmp_path / "merged")
    return tmp_path / "merged", info


def test_outputs(merged):
    out, info = merged
    assert info["samples_merged"] == 2 and info["proteins"] == 6
    summary = pl.read_csv(out / "samples.tsv", separator="\t")
    assert summary["sample_id"].to_list() == ["S1", "S_2"]
    s1 = summary.row(0, named=True)
    assert s1["basin"] == "Atlantic" and s1["proteins_per_mb"] == 2.0 and s1["pct_eggnog"] == 75.0
    assert s1["length_mean"] == round(1549 / 4, 1)
    # S_2 had no eggNOG file: null share, not 0 %, and absent from the COG matrix.
    assert summary.row(1, named=True)["pct_eggnog"] is None
    cog = pl.read_csv(out / "matrix_cog.tsv", separator="\t")
    assert cog["sample_id"].to_list() == ["S1"]
    lengths = pl.read_csv(out / "matrix_length_bin.tsv", separator="\t")
    assert lengths.columns == ["sample_id", "<100", "100-299", "300-999", ">=1000"]
    assert lengths.row(1) == ("S_2", 1, 1, 0, 0)
    assert (out / "kegg_decoder_input.tsv").read_text().splitlines() == ["S1_x\tK00001", "S1_x\tK00002"]
    names = pl.read_csv(out / "ko_names.tsv", separator="\t")
    assert set(names["ko"]) == {"K00001", "K00002"}
    assert json.loads((out / "merge_info.json").read_text())["formats"] == {"eggnog 2.1": 1, "dbcan 5": 1}


def test_missing_tally(tmp_path):
    s1 = write_sample(tmp_path, "S1", ["P1"])
    sheet = write_sheet(tmp_path / "s.tsv", [{"sample_id": "S1", "metaeuk_fasta": str(s1["metaeuk_fasta"])},
                                             {"sample_id": "S2", "metaeuk_fasta": str(s1["metaeuk_fasta"])}])
    samples = read_sheet(sheet)
    run_tally(samples[:1], tmp_path / "t", TallyConfig())
    with pytest.raises(InputError, match="no complete tally"):
        run_merge(samples, tmp_path / "t", tmp_path / "m")
    assert run_merge(samples, tmp_path / "t", tmp_path / "m", allow_missing=True)["missing"] == ["S2"]


def test_mixed_versions_refused(merged):
    out, _ = merged
    tallies = out.parent / "tallies"
    meta = tallies / "S_2.json"
    meta.write_text(meta.read_text().replace('"eukscape": "', '"eukscape": "0.0.1-was-'))
    samples = read_sheet(out.parent / "s.tsv", check_files=False)
    with pytest.raises(InputError, match="different EukScape versions"):
        run_merge(samples, tallies, out.parent / "m2")


def test_sheet_reserved_names_and_bom(tmp_path):
    files = write_sample(tmp_path, "S1", ["P1"])
    clash = write_sheet(tmp_path / "clash.tsv", [{"sample_id": "S1", "metaeuk_fasta": str(files["metaeuk_fasta"]),
                                                  "proteins": "x", "length_mean": "y"}])
    with pytest.raises(InputError, match="proteins, length_mean"):
        read_sheet(clash)
    # Excel writes a byte-order mark before the first column name.
    bom = tmp_path / "bom.tsv"
    bom.write_bytes(b"\xef\xbb\xbf" + f"sample_id\tmetaeuk_fasta\r\nS1\t{files['metaeuk_fasta']}\r\n".encode())
    assert read_sheet(bom)[0].sample_id == "S1"


def test_summary_columns_are_reserved():
    from eukscape.merge import SUMMARY_COLUMNS
    from eukscape.sheet import KNOWN_COLUMNS, RESERVED_COLUMNS

    assert set(SUMMARY_COLUMNS) <= set(RESERVED_COLUMNS) | set(KNOWN_COLUMNS)
