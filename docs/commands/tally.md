# eukscape tally

Reduces each sample to a small table of counts. This is the only step that reads the full tool output, and the
only one worth parallelising.

```bash
eukscape tally samples.tsv --out tallies/ --jobs 8
eukscape tally samples.tsv --out tallies/ --shard 3/40      # one block of a cluster array
eukscape tally samples.tsv --out tallies/ --sample S1 --sample S2
```

## Usage

<!-- usage: tally (written by docs/update_embeds.py from `eukscape tally --help`; do not edit by hand) -->
```text
usage: eukscape tally [-h] --out OUT [--sample SAMPLE | --shard SHARD] [--force]
                      [--protein-groups PROTEIN_GROUPS] [--length-bins LENGTH_BINS]
                      [--exon-bins EXON_BINS] [--dbcan-min-tools DBCAN_MIN_TOOLS] [--jobs JOBS]
                      sheet

positional arguments:
  sheet                 sample sheet (TSV)

options:
  -h, --help            show this help message and exit
  --out OUT             folder for the per-sample tallies
  --sample SAMPLE       sample_id to tally; repeatable
  --shard SHARD         K/N: the K-th of N contiguous blocks of rows (e.g. a Slurm array task)
  --force               re-tally samples whose tally is up to date
  --protein-groups PROTEIN_GROUPS
                        TSV with columns sample_id, protein_id, group, for all samples at once
  --length-bins LENGTH_BINS
                        protein length bin edges in aa, comma-separated (default: 100,300,1000)
  --exon-bins EXON_BINS
                        exons-per-protein bin edges, comma-separated (default: 2,4,10)
  --dbcan-min-tools DBCAN_MIN_TOOLS
                        run_dbcan 4 only: tools that must report a family (default: 2)
  --jobs JOBS           samples tallied in parallel (default: 1)
```
<!-- /usage -->

## What it does, per sample

1. Reads the MetaEuk FASTA: protein IDs, lengths (a trailing `*` not counted) and exon counts from the headers.
   Duplicate protein IDs are an error.
2. Reads the eggNOG-mapper annotations (only the columns it needs): COG categories and KEGG orthologs per protein.
3. Reads the run_dbcan overview: CAZy families per protein. For run_dbcan 5, restores the full protein IDs that
   run_dbcan cut to 80 characters (see [run_dbcan 5 shortens protein IDs](../guide/inputs.md#run_dbcan-5-shortens-protein-ids)).
4. Checks that every annotated protein ID is in the FASTA.
5. Reads the protein groups, if given.
6. Counts, for all proteins and for each protein group: proteins with each feature, length and exon bins, and the
   summary statistics. See [How the numbers are computed](../reference/methods.md) for the rules.
7. Counts the input bp from the contig FASTA when `input_bp` is not given.
8. Writes `<sample_id>.parquet` (the counts) and `<sample_id>.json` (what was read, with which settings).

Only one sample is held in memory at a time per process, and no protein-level data is written.

## Choosing samples

| option | tallies |
|---|---|
| (none) | every sample in the sheet |
| `--sample ID` (repeatable) | only these samples |
| `--shard K/N` | the K-th of N contiguous blocks of rows, K from 1; blocks are `ceil(samples / N)` rows |

## Up-to-date samples are skipped

A sample is skipped when its JSON exists and records the same settings (bins, `--dbcan-min-tools`) and the same
input files: path, size and modification time of every file, including the protein-groups file. Change a file,
re-run `tally`, and only that sample is redone. `--force` re-tallies everything selected.

A tally made by a different EukScape version is redone too, since a new version may count differently. When a
sample is redone, its old tally is removed first: if the new attempt fails, the sample has no tally (and `merge`
says so) rather than keeping its old counts.

Changing `--length-bins`, `--exon-bins` or `--dbcan-min-tools` makes every tally out of date, and `merge` refuses
to combine tallies made with different settings.

## Writing is atomic

The parquet is written to `.tmp` and renamed, then the JSON is written to `.tmp` and renamed last. A sample has a
complete tally exactly when its JSON exists, so a job killed mid-sample never leaves a tally that looks finished.

## Output

For each sample, in the `--out` folder:

- `<sample_id>.parquet`: the tally table (format in [Output files](../reference/outputs.md)), a few thousand rows.
- `<sample_id>.json`: the EukScape version, settings, every input's path, size and modification time, the formats
  detected, the number of proteins, proteins without an exon count, proteins with an eggNOG row, and run_dbcan IDs
  restored.

Progress is printed one line per sample:

```text
[S1] 2,814 proteins, 3,912 rows
[S2] skipped (up to date)
[S3] FAILED: runs/S3/dbcan/overview.tsv: 65 Gene ID(s) match no protein in runs/S3/predsResults.fas, ...
```

## Exit status

A failed sample does not stop the others. When all are done, the command exits 1 if any failed, listing them on
standard error, and 0 otherwise.
