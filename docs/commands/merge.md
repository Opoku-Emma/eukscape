# eukscape merge

Combines the tallies of all samples into dataset-wide tables.

```bash
eukscape merge samples.tsv --tallies tallies/ --out merged/
```

## Usage

<!-- usage: merge (written by docs/update_embeds.py from `eukscape merge --help`; do not edit by hand) -->
```text
usage: eukscape merge [-h] --tallies TALLIES --out OUT [--allow-missing] sheet

positional arguments:
  sheet              sample sheet (TSV) the tallies were made from

options:
  -h, --help         show this help message and exit
  --tallies TALLIES  folder written by tally
  --out OUT          folder for the merged tables
  --allow-missing    merge even if some samples have no tally
```
<!-- /usage -->

## Notes

- Stops if any sample in the sheet has no tally, unless `--allow-missing` is given.
- After adding or editing metadata columns in the sheet, re-run `merge`. There is no need to tally again.

## Output

| file | content |
|---|---|
| `samples.tsv` | one row per sample: metadata and summary statistics |
| `matrix_<kind>.tsv` | sample × feature counts for COG, KO, CAZy family and class, length bins and exon bins |
| `ko_names.tsv` | the gene name of each KO |
| `kegg_decoder_input.tsv`, `kegg_decoder_samples.tsv` | input for KEGG-Decoder |
| `tally_long.parquet` | all tallies in one table, read by `report` |
| `merge_info.json` | samples, settings and versions |

The columns are described in [Output files](../reference/outputs.md#merged-tables).
