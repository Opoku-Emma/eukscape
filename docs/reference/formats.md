# Supported input formats

EukScape recognises each file's format from its header line, never from its file name. `eukscape validate` prints
what it detected for every file before a long run. A file in a layout EukScape does not support stops it with a
message saying what was expected.

| tool | versions | recognised by | status |
|---|---|---|---|
| MetaEuk | 4–7 | FASTA headers with the MetaEuk field layout | tested on MetaEuk 7 |
| eggNOG-mapper | 2.1.x | header row starting `#query` | tested on 2.1.12 |
| eggNOG-mapper | 2.0.x | header row starting `#query_name` | supported through column aliases |
| eggNOG-mapper | 1.x | `KEGG_KOs`, `COG cat` columns | rejected: upgrade to 2.1 |
| eggNOG-mapper | any, with `--no_file_comments` | no header row | rejected: rerun without that option |
| run_dbcan | 5.x `overview.tsv` | `Gene ID` and `Recommend Results` columns | tested on 5.2.9 |
| run_dbcan | 4.x `overview.txt` | `Gene ID` and tool columns, no `Recommend Results` | supported; families from tool consensus |

## MetaEuk

EukScape reads the predicted proteins FASTA (`*.fas` from `easy-predict`). Each header is

```text
>target|contig|strand|bitscore|evalue|n_exons|low|high|exon_1|...|exon_n
```

and the whole first word is the protein ID. The layout has not changed from MetaEuk 4 to 7. Files with renamed
headers are accepted; exon counts are then unavailable (see {doc}`../guide/inputs`). Duplicate protein IDs are an
error.

## eggNOG-mapper

EukScape reads the `*.emapper.annotations` table, skipping the `##` comment lines, and uses four columns:

| EukScape uses | 2.1 column | 2.0 column |
|---|---|---|
| protein ID | `#query` | `#query_name` |
| COG categories | `COG_category` | `COG Functional cat.` |
| KEGG orthologs | `KEGG_ko` | `KEGG_ko` |
| gene name | `Preferred_name` | `Preferred_name` |

Other columns (GO terms, EC numbers, PFAMs...) are not read in this version.

## run_dbcan

run_dbcan 5 (`overview.tsv`)
: Families come from `Recommend Results`, run_dbcan's own consensus, `|`-separated. Protein IDs in `Gene ID` are
  restored to the full MetaEuk IDs (see {ref}`run-dbcan-ids`).

run_dbcan 4 (`overview.txt`)
: Families come from the tool columns (`HMMER`, `dbCAN_sub`, `DIAMOND`; also `eCAMI` and `Hotpep` in older
  releases), `+`-separated. A family counts when at least `--dbcan-min-tools` tools (default 2) report it, the rule
  run_dbcan 4 itself uses for its consensus column.

## Asking for another format

If a version of one of these tools is not recognised, please open an issue on
[GitHub](https://github.com/Opoku-Emma/eukscape/issues) with the tool's version and the first few lines of the
file.
