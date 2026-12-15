# eukscape tally

Counts the proteins, annotations, lengths and exons of each sample.

```bash
eukscape tally samples.tsv --out tallies/ --jobs 8
eukscape tally samples.tsv --out tallies/ --shard 3/40          # one task of a cluster array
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

## Notes

- Samples already tallied are skipped unless their input files, the settings or the EukScape version have changed.
  `--force` tallies them again.
- A failed sample does not stop the others. Failures are listed at the end and the exit status is 1.
- Use the same `--length-bins`, `--exon-bins` and `--dbcan-min-tools` for every sample in a study.

To spread samples over cluster jobs, see [Running on a cluster](../guide/cluster.md).

## Output

| file | content |
|---|---|
| `<sample_id>.parquet` | the sample's counts |
| `<sample_id>.json` | the input files, settings and version used |

The columns are described in [Output files](../reference/outputs.md#tallies).
