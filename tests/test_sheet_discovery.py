"""eukscape sheet: finding each sample's files in nested, flat and mixed layouts, content checks and errors.
Layouts are written into tmp_path with the conftest writers, so every expected path is visible here."""

from pathlib import Path

import pytest
from conftest import dbcan_id, header, write_dbcan, write_eggnog, write_fasta

from eukscape.cli import main
from eukscape.discover import build_sheet, owners
from eukscape.errors import InputError
from eukscape.sheet import read_sheet

## === START: Writers === ##
TARGETS = ["P1", "P2", "P3", "P4"]


def write_contigs(path: Path) -> Path:
    """A small nucleotide FASTA, as contigs."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(">NODE_1_length_120\n" + "ACGT" * 30 + "\n>NODE_2_length_60\n" + "ACGTN" * 12 + "\n")
    return path


def write_codon(path: Path) -> Path:
    """MetaEuk's *.codon.fas: MetaEuk headers over nucleotide sequence."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f">{header('P1')}\n" + "ATG" * 99 + "\n")
    return path


def write_uniinput(path: Path) -> Path:
    """run_dbcan's protein copy with IDs cut to 80 characters (not MetaEuk output)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f">{dbcan_id('P1')}\n" + "M" * 99 + "\n")
    return path


def proteins(path: Path) -> Path:
    """A MetaEuk protein FASTA at path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    write_fasta(path, TARGETS)
    return path


def eggnog_file(path: Path) -> Path:
    """An eggNOG-mapper 2.1 annotations file at path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    write_eggnog(path, TARGETS)
    return path


def dbcan_file(path: Path) -> Path:
    """A run_dbcan 5 overview.tsv at path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    write_dbcan(path, TARGETS)
    return path


def nested_sample(root: Path, sample: str) -> dict[str, Path]:
    """One sample as metaeuk easy-predict + emapper + run_dbcan write it into root/sample, with by-products."""
    folder = root / sample
    write_codon(folder / "predsResults.codon.fas")
    write_uniinput(folder / "dbcan" / "uniInput.faa")
    (folder / f"{sample}.emapper.hits").write_text("x\n")
    return {"metaeuk_fasta": proteins(folder / "predsResults.fas"),
            "eggnog": eggnog_file(folder / f"{sample}.emapper.annotations"),
            "dbcan": dbcan_file(folder / "dbcan" / "overview.tsv"),
            "contigs": write_contigs(folder / "eukaryotic_contigs.fasta")}


def metadata(path: Path, rows: list[dict[str, str]]) -> Path:
    """A metadata TSV with the rows' columns in first-seen order."""
    columns = list(dict.fromkeys(c for row in rows for c in row))
    path.write_text("\n".join(["\t".join(columns)] + ["\t".join(row.get(c, "") for c in columns)
                                                       for row in rows]) + "\n")
    return path


def sheet_rows(path: Path) -> tuple[list[str], dict[str, dict[str, str]]]:
    """(header, {sample_id: row}) of a written sheet."""
    lines = path.read_text().splitlines()
    columns = lines[0].split("\t")
    rows = [dict(zip(columns, line.split("\t"))) for line in lines[1:]]
    return columns, {row["sample_id"]: row for row in rows}


def build(meta: Path, out: Path, roots: dict, patterns: dict | None = None) -> dict:
    """build_sheet with roots / patterns given by sheet column."""
    return build_sheet(meta, roots, patterns or {}, out)
## === END: Writers === ##


## === START: Layouts === ##
def test_nested_layout(tmp_path):
    root = tmp_path / "runs"
    s1 = nested_sample(root, "S1")
    # A deeper layout for the second sample.
    s2 = {"metaeuk_fasta": proteins(root / "S2" / "metaeuk" / "predicted_proteins.fasta"),
          "dbcan": dbcan_file(root / "S2" / "dbcan" / "overview.tsv")}
    meta = metadata(tmp_path / "meta.tsv", [{"sample_id": "S1"}, {"sample_id": "S2"}])
    info = build(meta, tmp_path / "samples.tsv", dict.fromkeys(("metaeuk_fasta", "eggnog", "dbcan", "contigs"),
                                                                root))
    columns, rows = sheet_rows(tmp_path / "samples.tsv")
    assert columns == ["sample_id", "metaeuk_fasta", "eggnog", "dbcan", "contigs"]
    for column, path in s1.items():
        assert rows["S1"][column] == str(path)
    assert rows["S2"]["metaeuk_fasta"] == str(s2["metaeuk_fasta"])
    assert rows["S2"]["dbcan"] == str(s2["dbcan"])
    assert rows["S2"]["eggnog"] == "" and rows["S2"]["contigs"] == ""
    assert info["columns"]["eggnog"] == ("search", 1, 1)
    assert info["columns"]["metaeuk_fasta"] == ("search", 2, 0)


def test_flat_layout_s1_not_s10(tmp_path):
    root = tmp_path / "flat"
    expected = {}
    for sample in ("S1", "S10"):
        expected[sample] = {"metaeuk_fasta": proteins(root / f"{sample}.fas"),
                            "eggnog": eggnog_file(root / f"{sample}.emapper.annotations"),
                            "dbcan": dbcan_file(root / f"{sample}_overview.tsv"),
                            "contigs": write_contigs(root / f"{sample}-contigs.fa")}
        write_codon(root / f"{sample}.codon.fas")
    meta = metadata(tmp_path / "meta.tsv", [{"sample_id": "S1"}, {"sample_id": "S10"}])
    build(meta, tmp_path / "samples.tsv", dict.fromkeys(("metaeuk_fasta", "eggnog", "dbcan", "contigs"), root))
    _, rows = sheet_rows(tmp_path / "samples.tsv")
    for sample, files in expected.items():
        for column, path in files.items():
            assert rows[sample][column] == str(path)


def test_mixed_dirs(tmp_path):
    proteins(tmp_path / "metaeuk" / "S1" / "predsResults.fas")
    proteins(tmp_path / "metaeuk" / "S2" / "predsResults.fas")
    eggnog_file(tmp_path / "eggnog" / "S1.emapper.annotations")
    dbcan_file(tmp_path / "dbcan" / "batch_a" / "S2" / "overview.tsv")
    meta = metadata(tmp_path / "meta.tsv", [{"sample_id": "S1"}, {"sample_id": "S2"}])
    build(meta, tmp_path / "out" / "samples.tsv", {"metaeuk_fasta": tmp_path / "metaeuk",
                                                   "eggnog": tmp_path / "eggnog", "dbcan": tmp_path / "dbcan"})
    columns, rows = sheet_rows(tmp_path / "out" / "samples.tsv")
    assert columns == ["sample_id", "metaeuk_fasta", "eggnog", "dbcan"]
    assert rows["S1"]["eggnog"].endswith("eggnog/S1.emapper.annotations") and rows["S2"]["eggnog"] == ""
    assert rows["S2"]["dbcan"].endswith("batch_a/S2/overview.tsv") and rows["S1"]["dbcan"] == ""
    assert all(Path(r["metaeuk_fasta"]).is_absolute() for r in rows.values())
    samples = read_sheet(tmp_path / "out" / "samples.tsv")
    assert samples[1].eggnog is None and samples[0].dbcan is None


def test_skips_unfinished_folders(tmp_path):
    proteins(tmp_path / "r" / "S1" / "predsResults.fas")
    proteins(tmp_path / "r" / "S1.inprogress" / "S1" / "predsResults.fas")
    proteins(tmp_path / "r" / "S1" / "run.failed_2" / "predsResults.fas")
    meta = metadata(tmp_path / "meta.tsv", [{"sample_id": "S1"}])
    build(meta, tmp_path / "samples.tsv", {"metaeuk_fasta": tmp_path / "r"})
    _, rows = sheet_rows(tmp_path / "samples.tsv")
    assert rows["S1"]["metaeuk_fasta"] == str(tmp_path / "r" / "S1" / "predsResults.fas")


def test_owners():
    ids = {"S1", "S10", "S1_A"}
    assert owners(("S10", "predsResults.fas"), ids) == {"S10"}
    assert owners(("S10.fas",), ids) == {"S10"}
    assert owners(("S1_A_overview.tsv",), ids) == {"S1_A"}
    assert owners(("S1", "S1.emapper.annotations"), ids) == {"S1"}
    assert owners(("S100.fas",), ids) == set()
    assert owners(("S1", "S10.fas"), ids) == {"S1", "S10"}
## === END: Layouts === ##


## === START: Options and metadata === ##
def test_pattern(tmp_path):
    root = tmp_path / "r"
    wanted = proteins(root / "S1" / "metaeuk" / "predicted_proteins.fasta")
    proteins(root / "S1" / "old" / "predsResults.fas")
    meta = metadata(tmp_path / "meta.tsv", [{"sample_id": "S1"}])
    with pytest.raises(InputError, match="--metaeuk-pattern"):
        build(meta, tmp_path / "samples.tsv", {"metaeuk_fasta": root})
    info = build(meta, tmp_path / "samples.tsv", {"metaeuk_fasta": root},
                 {"metaeuk_fasta": "{sample}/metaeuk/predicted_proteins.fasta"})
    _, rows = sheet_rows(tmp_path / "samples.tsv")
    assert rows["S1"]["metaeuk_fasta"] == str(wanted)
    assert info["columns"]["metaeuk_fasta"] == ("pattern", 1, 0)
    with pytest.raises(InputError, match="must contain"):
        build(meta, tmp_path / "samples.tsv", {"metaeuk_fasta": root}, {"metaeuk_fasta": "proteins.fas"})


def test_metadata_passthrough(tmp_path):
    nested_sample(tmp_path / "r", "S1")
    nested_sample(tmp_path / "r", "S2")
    write_contigs(tmp_path / "mine" / "S1.fna")
    meta = metadata(tmp_path / "meta.tsv", [
        {"sample_id": "S2", "basin": "Pacific", "contigs": "", "input_bp": "5000", "depth_m": "200"},
        {"sample_id": "S1", "basin": "Atlantic", "contigs": "mine/S1.fna", "input_bp": "", "depth_m": "5"}])
    info = build(meta, tmp_path / "samples.tsv", dict.fromkeys(("metaeuk_fasta", "eggnog", "dbcan", "contigs"),
                                                                tmp_path / "r"))
    columns, rows = sheet_rows(tmp_path / "samples.tsv")
    assert columns == ["sample_id", "metaeuk_fasta", "eggnog", "dbcan", "contigs", "input_bp", "basin", "depth_m"]
    # The user's contigs column is kept (made absolute), not searched.
    assert rows["S1"]["contigs"] == str(tmp_path / "mine" / "S1.fna") and rows["S2"]["contigs"] == ""
    assert rows["S2"]["input_bp"] == "5000" and rows["S1"]["basin"] == "Atlantic"
    assert info["columns"]["contigs"] == ("metadata", 1, 1)
    assert [s.sample_id for s in read_sheet(tmp_path / "samples.tsv")] == ["S2", "S1"]


def test_bad_metadata(tmp_path):
    proteins(tmp_path / "r" / "S1.fas")
    with pytest.raises(InputError, match="duplicate sample_id S1"):
        build(metadata(tmp_path / "m1.tsv", [{"sample_id": "S1"}, {"sample_id": "S1"}]), tmp_path / "o.tsv",
              {"metaeuk_fasta": tmp_path / "r"})
    with pytest.raises(InputError, match="no sample_id column"):
        build(metadata(tmp_path / "m2.tsv", [{"sample": "S1"}]), tmp_path / "o.tsv",
              {"metaeuk_fasta": tmp_path / "r"})
    with pytest.raises(InputError, match="give --metaeuk"):
        build(metadata(tmp_path / "m3.tsv", [{"sample_id": "S1"}]), tmp_path / "o.tsv", {})
## === END: Options and metadata === ##


## === START: Errors === ##
def test_missing_metaeuk(tmp_path):
    proteins(tmp_path / "r" / "S1.fas")
    write_codon(tmp_path / "r" / "S2.codon.fas")
    meta = metadata(tmp_path / "meta.tsv", [{"sample_id": "S1"}, {"sample_id": "S2"}, {"sample_id": "S3"}])
    with pytest.raises(InputError, match="2 sample") as error:
        build(meta, tmp_path / "samples.tsv", {"metaeuk_fasta": tmp_path / "r"})
    assert "S2; rejected" in str(error.value) and "nucleotide" in str(error.value) and "S3" in str(error.value)
    assert not (tmp_path / "samples.tsv").exists()


def test_ambiguous(tmp_path):
    proteins(tmp_path / "r" / "S1" / "a.fas")
    proteins(tmp_path / "r" / "S1" / "b.faa")
    meta = metadata(tmp_path / "meta.tsv", [{"sample_id": "S1"}])
    with pytest.raises(InputError, match="several candidate") as error:
        build(meta, tmp_path / "samples.tsv", {"metaeuk_fasta": tmp_path / "r"})
    assert "a.fas" in str(error.value) and "b.faa" in str(error.value)


def test_unplaceable(tmp_path):
    proteins(tmp_path / "r" / "S1" / "S10.fas")
    meta = metadata(tmp_path / "meta.tsv", [{"sample_id": "S1"}, {"sample_id": "S10"}])
    with pytest.raises(InputError, match="more than one sample"):
        build(meta, tmp_path / "samples.tsv", {"metaeuk_fasta": tmp_path / "r"})


def test_wrong_content_optional(tmp_path):
    proteins(tmp_path / "r" / "S1.fas")
    (tmp_path / "r" / "S1.emapper.annotations").write_text("query\tCOG\nP1\tK\n")
    meta = metadata(tmp_path / "meta.tsv", [{"sample_id": "S1"}])
    info = build(meta, tmp_path / "samples.tsv", {"metaeuk_fasta": tmp_path / "r", "eggnog": tmp_path / "r"})
    assert info["columns"]["eggnog"] == ("search", 0, 1)
    assert "no header row" in info["rejected"][0]
## === END: Errors === ##


## === START: CLI === ##
def test_cli_sheet_then_validate(tmp_path, capsys):
    root = tmp_path / "runs"
    nested_sample(root, "S1")
    nested_sample(root, "S10")
    meta = metadata(tmp_path / "meta.tsv", [{"sample_id": "S1", "site": "a"}, {"sample_id": "S10", "site": "b"}])
    out = tmp_path / "sheets" / "samples.tsv"
    args = ["sheet", str(meta), "--out", str(out)] + [x for o in ("metaeuk", "eggnog", "dbcan", "contigs")
                                                      for x in (f"--{o}", str(root))]
    assert main(args) == 0
    printed = capsys.readouterr().out
    assert "2 samples" in printed and "eggnog" in printed
    assert main(["validate", str(out)]) == 0
    samples = read_sheet(out)
    assert samples[1].metaeuk_fasta == root / "S10" / "predsResults.fas"
    assert samples[0].metadata == {"site": "a"}


def test_cli_error(tmp_path, capsys):
    meta = metadata(tmp_path / "meta.tsv", [{"sample_id": "S1"}])
    assert main(["sheet", str(meta), "--out", str(tmp_path / "o.tsv"), "--metaeuk", str(tmp_path / "nope")]) == 1
    assert "not a directory" in capsys.readouterr().err
## === END: CLI === ##
