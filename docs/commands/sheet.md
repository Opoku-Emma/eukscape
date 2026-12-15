# eukscape sheet

Finds each sample's input files and writes the sample sheet.

```bash
eukscape sheet metadata.tsv --out samples.tsv \
    --metaeuk runs/ --eggnog runs/ --dbcan runs/ --contigs assemblies/
```

## Usage

<!-- usage: sheet (written by docs/update_embeds.py from `eukscape sheet --help`; do not edit by hand) -->
```text
usage: eukscape sheet [-h] --out OUT [--metaeuk DIR] [--metaeuk-pattern TEMPLATE] [--eggnog DIR]
                      [--eggnog-pattern TEMPLATE] [--dbcan DIR] [--dbcan-pattern TEMPLATE]
                      [--contigs DIR] [--contigs-pattern TEMPLATE]
                      metadata

positional arguments:
  metadata              TSV with a sample_id column and any metadata columns

options:
  -h, --help            show this help message and exit
  --out OUT             sample sheet to write
  --metaeuk DIR         folder searched for each sample's MetaEuk protein FASTA
  --metaeuk-pattern TEMPLATE
                        path under --metaeuk with {sample}, e.g. '{sample}/file'; skips the search
  --eggnog DIR          folder searched for each sample's eggNOG-mapper .emapper.annotations file
  --eggnog-pattern TEMPLATE
                        path under --eggnog with {sample}, e.g. '{sample}/file'; skips the search
  --dbcan DIR           folder searched for each sample's run_dbcan overview.tsv / overview.txt
  --dbcan-pattern TEMPLATE
                        path under --dbcan with {sample}, e.g. '{sample}/file'; skips the search
  --contigs DIR         folder searched for each sample's contig FASTA
  --contigs-pattern TEMPLATE
                        path under --contigs with {sample}, e.g. '{sample}/file'; skips the search
```
<!-- /usage -->

## Notes

- `--metaeuk` is required unless the metadata already has a `metaeuk_fasta` column. The folders can all be the same.
- Use a pattern when files can't be matched by sample ID, or to avoid scanning a very large folder:
  `--metaeuk-pattern '{sample}/05_metaeuk/proteins.fasta'`.
- Nothing is written if there is an error.

[The sample sheet](../guide/sample-sheet.md) describes the metadata file and how files are matched to samples.

## Output

The sample sheet, with absolute paths, and a summary of the files found:

```text
Wrote samples.tsv: 300 samples
  metaeuk_fasta      300 found  [search]
  eggnog             300 found  [search]
  dbcan              296 found, 4 blank (not run)  [search]
  contigs        not searched
Next: eukscape validate samples.tsv
```
