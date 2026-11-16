"""Feature rules shared by the parsers: COG letters, KO lists, CAZy family folding and class.
Shared by the eggNOG-mapper and run_dbcan readers."""

import re

## === START: Names === ##
NONE_VALUES = frozenset({"", "-"})
COG_NAMES = {
    "J": "Translation, ribosomal structure and biogenesis", "A": "RNA processing and modification",
    "K": "Transcription", "L": "Replication, recombination and repair", "B": "Chromatin structure and dynamics",
    "D": "Cell cycle control, cell division, chromosome partitioning", "Y": "Nuclear structure",
    "V": "Defense mechanisms", "T": "Signal transduction mechanisms", "M": "Cell wall/membrane/envelope biogenesis",
    "N": "Cell motility", "Z": "Cytoskeleton", "W": "Extracellular structures",
    "U": "Intracellular trafficking, secretion, and vesicular transport",
    "O": "Posttranslational modification, protein turnover, chaperones", "X": "Mobilome: prophages, transposons",
    "C": "Energy production and conversion", "G": "Carbohydrate transport and metabolism",
    "E": "Amino acid transport and metabolism", "F": "Nucleotide transport and metabolism",
    "H": "Coenzyme transport and metabolism", "I": "Lipid transport and metabolism",
    "P": "Inorganic ion transport and metabolism",
    "Q": "Secondary metabolites biosynthesis, transport and catabolism", "R": "General function prediction only",
    "S": "Function unknown",
}
CAZY_CLASSES = {"GH": "glycoside hydrolases", "GT": "glycosyltransferases", "PL": "polysaccharide lyases",
                "CE": "carbohydrate esterases", "AA": "auxiliary activities", "CBM": "carbohydrate-binding modules"}
## === END: Names === ##

## === START: Rules === ##
_RANGE = re.compile(r"\(\d+-\d+\)$")
# HMM subfamilies (GH5_12) and dbCAN-sub / eCAMI subfamilies (GH5_e12).
_SUBFAMILY = re.compile(r"_e?\d+$")
_CLASS = re.compile(r"(CBM|GH|GT|PL|CE|AA)\d")


def items(value: str | None, sep: str = ",") -> list[str]:
    """Non-empty entries of an eggNOG / dbCAN list field ("-" and blank mean none)."""
    if value is None or value in NONE_VALUES:
        return []
    return [v.strip() for v in value.split(sep) if v.strip() not in NONE_VALUES]


def cog_letters(value: str | None) -> set[str]:
    """COG category letters of one protein ("KL" -> {K, L})."""
    if value is None or value in NONE_VALUES:
        return set()
    return {c for c in value if c.isalpha()}


def kos(value: str | None) -> set[str]:
    """KEGG orthologs of one protein, "ko:" prefix dropped."""
    return {k.removeprefix("ko:") for k in items(value)}


def cazy_family(name: str) -> str:
    """dbCAN name folded to its family: range and .hmm dropped, subfamily dropped, GT2_* -> GT2 (run_dbcan)."""
    name = _RANGE.sub("", name.strip()).removesuffix(".hmm")
    if name.startswith("GT2_"):
        return "GT2"
    return _SUBFAMILY.sub("", name)


def cazy_class(family: str) -> str:
    """CAZy class prefix of a family (GH, GT, ...), or "other" (cohesin, dockerin, SLH ...)."""
    match = _CLASS.match(family)
    return match.group(1) if match else "other"
## === END: Rules === ##
