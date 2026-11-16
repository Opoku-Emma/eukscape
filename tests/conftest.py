"""Shared fixtures: tiny MetaEuk / eggNOG-mapper 2.1 / run_dbcan 5 samples written into a temporary directory.
Expected counts in the tests follow from PROTEINS, EGGNOG and DBCAN below."""

from pathlib import Path

import pytest

## === START: Fixture data === ##
# target, exons, length (aa), trailing stop
PROTEINS = [("P1", 1, 99, ""), ("P2", 2, 150, "*"), ("P3", 4, 300, ""), ("P4", 10, 1000, "")]
EMAPPER_COLUMNS = ["#query", "seed_ortholog", "evalue", "score", "eggNOG_OGs", "max_annot_lvl", "COG_category",
                   "Description", "Preferred_name", "GOs", "EC", "KEGG_ko", "KEGG_Pathway", "KEGG_Module",
                   "KEGG_Reaction", "KEGG_rclass", "BRITE", "KEGG_TC", "CAZy", "BiGG_Reaction", "PFAMs"]
# target: COG_category, KEGG_ko, Preferred_name
EGGNOG = {"P1": ("KL", "ko:K00001,ko:K00002", "adhA"), "P2": ("-", "-", "-"), "P3": ("S", "ko:K00001", "adhB")}
DBCAN_COLUMNS = ["Gene ID", "EC#", "dbCAN_hmm", "dbCAN_sub", "DIAMOND", "#ofTools", "Recommend Results"]
# target: dbCAN_hmm, dbCAN_sub, DIAMOND, #ofTools, Recommend Results
DBCAN = {"P1": ("GH5_12(10-200)+CBM1(250-280)", "GH5_e12(12-198)", "GH5_12+CBM1", "3", "GH5_e12|CBM1"),
         "P3": ("GT2_Glycos_transf_2(5-150)", "-", "GT2", "2", "GT2_Glycos_transf_2"),
         "P4": ("-", "-", "GH16", "1", "-")}
## === END: Fixture data === ##


## === START: Writers === ##
CONTIG = "NODE_1045_length_83270_cov_16.104449"


def header(target: str) -> str:
    """A MetaEuk header with n_exons exon fields (8 + n fields), longer than 80 characters like real ones."""
    n = next(e for t, e, _, _ in PROTEINS if t == target)
    exons = "|".join(f"{6001 + 10 * i}[{6001 + 10 * i}]:{6006 + 10 * i}[{6006 + 10 * i}]:6[6]" for i in range(n))
    return f"{target}|{CONTIG}|+|423|5.386e-117|{n}|6001|{6006 + 10 * (n - 1)}|{exons}"


def dbcan_id(target: str) -> str:
    """The Gene ID run_dbcan 5 writes for a protein: its ID cut to 80 characters (no collisions here)."""
    return header(target)[:80]


def write_fasta(path: Path, targets: list[str]) -> None:
    """Proteins wrapped at 60 characters."""
    with open(path, "w") as handle:
        for target, _, length, stop in PROTEINS:
            if target in targets:
                seq = "M" * length + stop
                handle.write(f">{header(target)}\n")
                handle.writelines(seq[i:i + 60] + "\n" for i in range(0, len(seq), 60))


def write_eggnog(path: Path, targets: list[str]) -> None:
    """eggNOG-mapper 2.1 annotations with its comment lines, header row and a stray quote."""
    lines = ["## emapper-2.1.12", "## command: emapper.py -i proteins.fas", "\t".join(EMAPPER_COLUMNS)]
    for target in targets:
        if target not in EGGNOG:
            continue
        cog, ko, name = EGGNOG[target]
        row = dict.fromkeys(EMAPPER_COLUMNS, "-")
        row.update({"#query": header(target), "seed_ortholog": "2850.X1", "COG_category": cog, "KEGG_ko": ko,
                    "Preferred_name": name, "Description": 'a "quoted desc'})
        lines.append("\t".join(row[c] for c in EMAPPER_COLUMNS))
    lines += ["## 3 queries scanned", "## Total time (seconds): 1.0"]
    path.write_text("\n".join(lines) + "\n")


def write_dbcan(path: Path, targets: list[str]) -> None:
    """run_dbcan 5 overview.tsv, with Gene IDs cut to 80 characters as run_dbcan 5 does."""
    lines = ["\t".join(DBCAN_COLUMNS)]
    lines += ["\t".join([dbcan_id(t), "-", *DBCAN[t]]) for t in targets if t in DBCAN]
    path.write_text("\n".join(lines) + "\n")


def write_sample(root: Path, sample_id: str, targets: list[str]) -> dict[str, Path]:
    """FASTA, eggNOG and dbCAN files of one sample under root/sample_id."""
    folder = root / sample_id
    folder.mkdir(parents=True, exist_ok=True)
    files = {"metaeuk_fasta": folder / "predsResults.fas", "eggnog": folder / "out.emapper.annotations",
             "dbcan": folder / "overview.tsv"}
    write_fasta(files["metaeuk_fasta"], targets)
    write_eggnog(files["eggnog"], targets)
    write_dbcan(files["dbcan"], targets)
    return files


def write_sheet(path: Path, rows: list[dict[str, str]]) -> Path:
    """A sample sheet with the union of the rows' columns, in first-seen order."""
    columns = list(dict.fromkeys(c for row in rows for c in row))
    lines = ["\t".join(columns)] + ["\t".join(str(row.get(c, "")) for c in columns) for row in rows]
    path.write_text("\n".join(lines) + "\n")
    return path
## === END: Writers === ##


## === START: Fixtures === ##
@pytest.fixture
def one_sample(tmp_path):
    """(sheet path, files) for sample S1 with all four proteins and input_bp 2,000,000."""
    files = write_sample(tmp_path, "S1", ["P1", "P2", "P3", "P4"])
    sheet = write_sheet(tmp_path / "samples.tsv", [{"sample_id": "S1", **{k: str(v) for k, v in files.items()},
                                                    "input_bp": "2000000", "basin": "Atlantic"}])
    return sheet, files
## === END: Fixtures === ##
