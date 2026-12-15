# Supported formats

| tool | version | file | supported |
|---|---|---|---|
| MetaEuk | 4–7 | `*.fas` | yes |
| eggNOG-mapper | 2.1.2 and later | `*.emapper.annotations` | yes |
| eggNOG-mapper | before 2.1.2 | | no; annotate again with a newer version |
| run_dbcan | 5 | `overview.tsv` | yes |
| run_dbcan | 4 | `overview.txt` | yes |

EukScape is tested on MetaEuk 7, eggNOG-mapper 2.1.12 and run_dbcan 5.2.9 output. Files can be gzipped. The format is
detected from the file's header, not its name; [eukscape validate](../commands/validate.md) shows what was detected.

## Columns used

| tool | read from |
|---|---|
| MetaEuk | protein ID, sequence length, and the exon count in the header (`target\|contig\|strand\|bitscore\|evalue\|n_exons\|...`) |
| eggNOG-mapper | `#query`, `COG_category`, `KEGG_ko`, `Preferred_name` |
| run_dbcan 5 | `Gene ID`, `Recommend Results` |
| run_dbcan 4 | `Gene ID` and the result column of each tool |

MetaEuk files with renamed headers are accepted, but have no exon counts.

## run_dbcan 4 and 5

For run_dbcan 5, EukScape uses the families in `Recommend Results`. Version 4 has no such column, so a family is
counted when at least `--dbcan-min-tools` tools (default 2) report it. Results can differ between versions for proteins
with several domains. Use one version within a study.

## Incomplete files

Empty files, truncated `.gz` files and eggNOG-mapper files without the final `## N queries scanned` line are reported as
errors. They usually come from a job that was stopped early.

## Other formats

To request support for another version, open an [issue](https://github.com/Opoku-Emma/eukscape/issues) with the first few
lines of the file.
