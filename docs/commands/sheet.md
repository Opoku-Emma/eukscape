# eukscape sheet

Builds the sample sheet: finds each sample's MetaEuk, eggNOG-mapper, run_dbcan and contig files and writes them,
with your metadata, to one TSV.

```bash
eukscape sheet metadata.tsv --out samples.tsv \
    --metaeuk runs/ --eggnog runs/ --dbcan runs/ --contigs assemblies/
```

## Usage

```{argparse}
:module: eukscape.cli
:func: build_parser
:prog: eukscape
:path: sheet
```

## What it does

1. Reads the metadata file and checks the sample IDs (unique; letters, digits, `.`, `-`, `_`).
2. Scans each folder given once, recursively. When several options point at the same folder, it is scanned once
   for all of them.
3. Ties each candidate file to a sample, by an exact folder name or a file-name prefix followed by `.`, `_` or `-`.
4. Confirms each candidate from its first lines (a protein FASTA, an eggNOG-mapper header, a run_dbcan overview, a
   nucleotide FASTA).
5. Writes the sheet (absolute paths, metadata columns after the path columns) and prints a summary.

The full matching rules, with examples, are in {doc}`../guide/sample-sheet`.

## Output

A sample sheet with the columns `sample_id`, then the path columns found or given (`metaeuk_fasta`, `eggnog`,
`dbcan`, `contigs`, and any of `gff`, `protein_groups`, `input_bp` from your metadata), then your other metadata
columns in their original order. It is written to a temporary file and renamed, and only if there were no errors.

The summary on standard output:

```text
Wrote samples.tsv: 300 samples
  metaeuk_fasta      300 found  [search]
  eggnog             300 found  [search]
  dbcan              296 found, 4 blank (not run)  [search]
  contigs        not searched
Next: eukscape validate samples.tsv
```

Candidate files rejected by their content are listed on standard error (up to 10), for example a `.fasta` in the
MetaEuk folder that turned out to be nucleotide.

## Errors

| message | cause | fix |
|---|---|---|
| `no sample_id column` | the metadata's first line is not a tab-separated header with `sample_id` | add the header; check the file is tab-, not comma-separated |
| `N problem(s) in the metadata` | empty, duplicated or invalid sample IDs (all listed) | fix the IDs |
| `no MetaEuk protein FASTA found for N sample(s)` | no candidate, or every candidate rejected (reasons listed) | check `--metaeuk`, or use `--metaeuk-pattern` |
| `N sample(s) have several candidate files` | e.g. two protein FASTAs in a sample's folder | use `--<tool>-pattern` to name the right one |
| `N file(s) match more than one sample` | e.g. `S1/S10.fas` | rename, or use a pattern |
| `--metaeuk-pattern ...: must contain {sample}` | pattern without the placeholder | add `{sample}` |

## Exit status

0 when the sheet was written; 1 on any input problem (nothing is written).
