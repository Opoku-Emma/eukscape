# Supported input formats

EukScape recognises each file's format from its header line, never from its file name. `eukscape validate` prints
what it detected for every file before a long run. A file in a layout EukScape does not support stops it with a
message saying what was expected.

| tool | versions | recognised by | status |
|---|---|---|---|
| MetaEuk | 4–7 | FASTA headers with the MetaEuk field layout | tested on MetaEuk 7 |
| eggNOG-mapper | 2.1.2 and later | header row starting `#query`, with `COG_category` | tested on 2.1.12; header layout checked for 2.1.2 and 2.1.13 |
| eggNOG-mapper | 2.0.x, 2.1.0, 2.1.1 | `#query_name`, or `best_OG_cat` instead of `COG_category` | rejected: re-annotate with 2.1.2 or later |
| eggNOG-mapper | 1.x | `KEGG_KOs`, `COG cat` columns | rejected: re-annotate with 2.1.2 or later |
| run_dbcan | 5.x `overview.tsv` | `Gene ID` and `Recommend Results` columns | tested on 5.2.9 |
| run_dbcan | 4.x `overview.txt` | `Gene ID` and tool columns, no `Recommend Results` | supported; families from a per-family tool vote |

Any of these files may be gzipped (`.gz`).

## Empty and incomplete files

A job that is killed (out of time or memory) often leaves an empty or cut-off file. EukScape stops on these rather
than count the sample as "ran, found nothing":

- An empty (0-byte) MetaEuk FASTA, eggNOG-mapper or run_dbcan file is an error. If the tool was not run for a
  sample, leave that cell of the sample sheet blank instead.
- An eggNOG-mapper file whose `##` comment lines are present must end with the `## N queries scanned` footer that
  eggNOG-mapper writes last; without it the file is incomplete. Files written with `--no_file_comments` have no
  footer, so their completeness cannot be checked: `validate` reports them as "2.1 (no comment lines)".
- A truncated `.gz` file fails that sample's tally with "an input could not be read"; the other samples go on.

## MetaEuk

EukScape reads the predicted proteins FASTA (`*.fas` from `easy-predict`). Each header is

```text
>target|contig|strand|bitscore|evalue|n_exons|low|high|exon_1|...|exon_n
```

and the whole first word is the protein ID. The layout has not changed from MetaEuk 4 to 7. Files with renamed
headers are accepted; exon counts are then unavailable (see [Preparing the inputs](../guide/inputs.md)). Duplicate protein IDs are an
error.

## eggNOG-mapper

EukScape reads the `*.emapper.annotations` table, skipping the `##` comment lines, and uses four columns:

| EukScape uses | column |
|---|---|
| protein ID | `#query` |
| COG categories | `COG_category` |
| KEGG orthologs | `KEGG_ko` |
| gene name | `Preferred_name` |

Releases before 2.1.2 name these columns differently (2.0.x: `#query_name`; 2.0.x to 2.1.1: `best_OG_cat` and
`narr_OG_cat` in place of `COG_category`). Their COG column is not known to match `COG_category` exactly, so those
releases are rejected rather than read through guessed aliases.

Other columns (GO terms, EC numbers, PFAMs...) are not read in this version.

## run_dbcan

**run_dbcan 5 (`overview.tsv`)**

Families come from `Recommend Results`, run_dbcan's own consensus, `|`-separated. Protein IDs in `Gene ID` are
restored to the full MetaEuk IDs (see [run_dbcan 5 shortens protein IDs](../guide/inputs.md#run_dbcan-5-shortens-protein-ids)). run_dbcan 5.0 and 5.1 do not shorten IDs; their
full IDs are matched as they are.

**run_dbcan 4 (`overview.txt`)**

Families come from the tool columns (`HMMER`, `dbCAN_sub`, `DIAMOND`; also `eCAMI` and `Hotpep` in older
releases), `+`-separated. A family counts when at least `--dbcan-min-tools` tools (default 2) report that family. This is
stricter than run_dbcan's own rule, which keeps a protein found by at least two tools and takes its families from
the HMM and dbCAN-sub hits. For multi-domain proteins the two can differ, so run_dbcan 4 and 5 samples are close
but not strictly comparable; keep one version within a study where you can.

## Asking for another format

If a version of one of these tools is not recognised, please open an issue on
[GitHub](https://github.com/Opoku-Emma/eukscape/issues) with the tool's version and the first few lines of the
file.
