# eukscape merge

Combines every sample's tally into dataset-wide tables.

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

## What it does

1. Reads the sample sheet (for the list of samples and their metadata; the tool files are not opened).
2. Finds a complete tally for every sample. Without `--allow-missing`, any sample without one stops the merge, and
   all of them are listed.
3. Checks that every tally was made with the same settings (bins and `--dbcan-min-tools`) and the same EukScape
   version.
4. Stacks the tallies and writes the outputs below.

It takes seconds even for thousands of samples, because the tallies are already small. Re-run it whenever you add
or change metadata columns in the sheet; there is no need to re-tally.

## Output

| file | content |
|---|---|
| `tally_long.parquet` | all tallies stacked; the input to `report` |
| `samples.tsv` | one row per sample: metadata, proteins, input bp, proteins per Mb, % annotated, length and exon summary |
| `matrix_<kind>.tsv` | sample × feature counts for `cog`, `ko`, `cazy_family`, `cazy_class`, `length_bin`, `exon_bin` |
| `ko_names.tsv` | each KO with its most common gene name across the dataset |
| `kegg_decoder_input.tsv` | KO presence per sample, for KEGG-Decoder |
| `kegg_decoder_samples.tsv` | sample IDs as written in the KEGG-Decoder file |
| `merge_info.json` | samples merged and missing, versions, settings, formats, total proteins |

Every column is described in [Output files](../reference/outputs.md).

## Errors

| message | cause | fix |
|---|---|---|
| `N sample(s) have no complete tally` | tally not run or failed for those samples | re-run `tally`, or pass `--allow-missing` |
| `no tallies found` | wrong `--tallies` folder | check the path |
| `tallies ... were made with different settings` | tallies from runs with different bins | re-tally with one setting (`--force`) |
| `tallies ... were made by different EukScape versions` | EukScape upgraded between tally runs | re-run `tally` (samples tallied by the current version are kept) |
| `sample IDs collide once '_' is replaced by '-'` | e.g. `S_1` and `S-1` (KEGG-Decoder splits names at `_`) | rename one sample |

## Exit status

0 on success; 1 on any of the errors above.
