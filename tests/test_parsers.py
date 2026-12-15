"""Parsers and feature rules: MetaEuk headers and lengths, eggNOG-mapper and run_dbcan version detection."""

import gzip

import pytest
from conftest import header, write_fasta

from eukscape.errors import InputError
from eukscape.parsers import dbcan, eggnog, metaeuk
from eukscape.parsers.features import cazy_class, cazy_family, cog_letters, kos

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


# Header rows as earlier releases write them (from each release's ANNOTATIONS_HEADER), cut to the columns that matter.
OLD_LAYOUTS = {
    "2.0.5": "# emapper version: emapper-2.0.5\n#query_name\tseed_eggNOG_ortholog\tKEGG_ko\tbest_og_cat\n",
    "2.0.8": "## emapper-2.0.8\n#query_name\tseed_eggNOG_ortholog\tKEGG_ko\tnarr_og_cat\tbest_og_cat\n",
    "2.1.0": "## emapper-2.1.0\n#query\tseed_ortholog\tKEGG_ko\tnarr_OG_cat\tbest_OG_cat\n",
}


@pytest.mark.parametrize("release", sorted(OLD_LAYOUTS))
def test_eggnog_before_212_rejected(tmp_path, release):
    path = tmp_path / "old.emapper.annotations"
    path.write_text(OLD_LAYOUTS[release] + "p1\tx\tko:K00001\tC\n## 1 queries scanned\n")
    with pytest.raises(InputError, match="before 2.1.2"):
        eggnog.detect(path)


def test_eggnog_rejected(tmp_path):
    v1 = tmp_path / "v1.tsv"
    v1.write_text("#query_name\tseed_eggNOG_ortholog\tKEGG_KOs\tCOG cat\n")
    headerless = tmp_path / "bare.tsv"
    headerless.write_text("p1\tx\t1e-5\n")
    empty = tmp_path / "empty.emapper.annotations"
    empty.write_text("")
    with pytest.raises(InputError, match="1.x"):
        eggnog.detect(v1)
    with pytest.raises(InputError, match="no header"):
        eggnog.detect(headerless)
    with pytest.raises(InputError, match="0 bytes"):
        eggnog.detect(empty)


def test_eggnog_truncated(one_sample, tmp_path):
    """A killed job: comment lines at the top but no '## N queries scanned' footer."""
    _, files = one_sample
    lines = files["eggnog"].read_text().splitlines()
    cut = tmp_path / "cut.emapper.annotations"
    cut.write_text("\n".join(lines[:-3]) + "\n")
    with pytest.raises(InputError, match="incomplete"):
        eggnog.detect(cut)


def test_eggnog_no_file_comments(one_sample, tmp_path):
    """--no_file_comments drops the ## lines only; the header row is still there and the file is read."""
    _, files = one_sample
    bare = tmp_path / "bare.emapper.annotations"
    bare.write_text("".join(line + "\n" for line in files["eggnog"].read_text().splitlines()
                            if not line.startswith("##")))
    table, version = eggnog.read(bare)
    assert version == "2.1 (no comment lines)" and table.height == 3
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


def test_dbcan_gzipped_and_empty(one_sample, tmp_path):
    _, files = one_sample
    packed = tmp_path / "overview.tsv.gz"
    packed.write_bytes(gzip.compress(files["dbcan"].read_bytes()))
    assert dbcan.read(packed)[0].height == dbcan.read(files["dbcan"])[0].height == 3
    empty = tmp_path / "overview.tsv"
    empty.write_text("")
    with pytest.raises(InputError, match="0 bytes"):
        dbcan.detect(empty)
## === END: run_dbcan === ##


## === START: Line endings === ##
def test_windows_line_endings(one_sample, tmp_path):
    """Files that passed through Windows keep their version: the last header column must not carry a \\r."""
    _, files = one_sample
    crlf = tmp_path / "overview.tsv"
    crlf.write_bytes(files["dbcan"].read_bytes().replace(b"\n", b"\r\n"))
    assert dbcan.detect(crlf) == "5"
    assert dbcan.read(crlf)[0].height == dbcan.read(files["dbcan"])[0].height
    eggnog_crlf = tmp_path / "out.emapper.annotations"
    eggnog_crlf.write_bytes(files["eggnog"].read_bytes().replace(b"\n", b"\r\n"))
    assert eggnog.read(eggnog_crlf)[0].height == 3
## === END: Line endings === ##
