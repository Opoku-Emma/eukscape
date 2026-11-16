"""Parsers and feature rules: MetaEuk headers and lengths, eggNOG-mapper and run_dbcan version detection."""

import pytest
from conftest import header, write_fasta

from metavisualize.errors import InputError
from metavisualize.parsers import dbcan, eggnog, metaeuk
from metavisualize.parsers.features import cazy_class, cazy_family, cog_letters, kos

## === START: MetaEuk === ##
REAL_HEADER = ("A0A062XM11|NODE_1045_length_8327_cov_6.104449|+|423|5.386e-117|2|6422|8007|"
               "6422[6422]:7426[7426]:1005[1005]|7462[7462]:8007[8007]:546[546]")


def test_exons_from_header():
    assert metaeuk.exons_from_header(REAL_HEADER) == 2
    assert metaeuk.exons_from_header(header("P4")) == 10
    assert metaeuk.exons_from_header("protein_1") is None
    # Field count disagrees with n_exons: not a MetaEuk header.
    assert metaeuk.exons_from_header(REAL_HEADER.rsplit("|", 1)[0]) is None


def test_read_proteins(tmp_path):
    path = tmp_path / "p.fas"
    write_fasta(path, ["P1", "P2", "P3", "P4"])
    table = metaeuk.read_proteins(path)
    assert table["length"].to_list() == [99, 150, 300, 1000]  # P2's trailing * not counted
    assert table["exons"].to_list() == [1, 2, 4, 10]


def test_duplicate_ids(tmp_path):
    path = tmp_path / "p.fas"
    path.write_text(">a\nMM\n>a\nMM\n")
    with pytest.raises(InputError, match="duplicate"):
        metaeuk.read_proteins(path)
## === END: MetaEuk === ##


## === START: Feature rules === ##
@pytest.mark.parametrize("name, family", [("GH5_12", "GH5"), ("GH5_e12", "GH5"), ("CBM1(250-280)", "CBM1"),
                                          ("GT2_Glycos_transf_2", "GT2"), ("GH5_12.hmm", "GH5"), ("AA3", "AA3")])
def test_cazy_family(name, family):
    assert cazy_family(name) == family


def test_cazy_class():
    assert [cazy_class(f) for f in ("CBM1", "GH5", "CE1", "cohesin")] == ["CBM", "GH", "CE", "other"]


def test_cog_and_ko():
    assert cog_letters("KL") == {"K", "L"}
    assert cog_letters("-") == set() and cog_letters(None) == set()
    assert kos("ko:K00001,ko:K00002") == {"K00001", "K00002"}
    assert kos("-") == set()
## === END: Feature rules === ##


## === START: eggNOG-mapper === ##
def test_eggnog_21(one_sample):
    _, files = one_sample
    table, version = eggnog.read(files["eggnog"])
    assert version == "2.1"
    assert table.columns == ["protein_id", "cog", "ko", "name"]
    assert table.height == 3


def test_eggnog_20_aliases(tmp_path):
    path = tmp_path / "old.emapper.annotations"
    path.write_text("#query_name\tseed_eggNOG_ortholog\tPreferred_name\tKEGG_ko\tCOG Functional cat.\n"
                    "p1\tx\tadh\tko:K00001\tC\n")
    table, version = eggnog.read(path)
    assert version == "2.0"
    assert table.row(0) == ("p1", "C", "ko:K00001", "adh")


def test_eggnog_rejected(tmp_path):
    v1 = tmp_path / "v1.tsv"
    v1.write_text("#query_name\tseed_eggNOG_ortholog\tKEGG_KOs\tCOG cat\n")
    headerless = tmp_path / "bare.tsv"
    headerless.write_text("p1\tx\t1e-5\n")
    with pytest.raises(InputError, match="1.x"):
        eggnog.detect(v1)
    with pytest.raises(InputError, match="no header"):
        eggnog.detect(headerless)
## === END: eggNOG-mapper === ##


## === START: run_dbcan === ##
def test_dbcan_v5(one_sample):
    _, files = one_sample
    table, version = dbcan.read(files["dbcan"])
    assert version == "5"
    got = {(p.split("|")[0], f) for p, f in table.iter_rows()}
    # P4 has one tool only, so no recommendation.
    assert got == {("P1", "GH5"), ("P1", "CBM1"), ("P3", "GT2")}


def test_dbcan_id_map():
    """run_dbcan 5's renaming: cut to 80, _N on collisions of changed IDs only, | -> - for JGI IDs."""
    long_a, long_b = "x" * 80 + "a", "x" * 80 + "b"
    mapping = dbcan.id_map(["short", long_a, long_b, "JGI|123|y"])
    assert mapping == {"short": "short", "x" * 80: long_a, "x" * 80 + "_1": long_b, "JGI-123-y": "JGI|123|y"}
    # A cut ID first, then an unchanged ID equal to it: run_dbcan gives both one ID, so refuse to guess.
    assert dbcan.id_map([long_a, "x" * 80])["x" * 80] is None
    # The other order is fine: the cut one comes second and gets _1.
    assert dbcan.id_map(["x" * 80, long_a]) == {"x" * 80: "x" * 80, "x" * 80 + "_1": long_a}


def test_dbcan_v4_consensus(tmp_path):
    path = tmp_path / "overview.txt"
    path.write_text("Gene ID\tEC#\tHMMER\tdbCAN_sub\tDIAMOND\t#ofTools\n"
                    "p1\t-\tGH5_12(1-100)+CBM1(120-150)\tGH5_e3(2-99)\tGH5_12\t3\n")
    table, version = dbcan.read(path, min_tools=2)
    assert version == "4"
    assert table.rows() == [("p1", "GH5")]  # CBM1 reported by one tool only
## === END: run_dbcan === ##
