# Commands overview

EukScape is one command line program with six subcommands:

```text
eukscape sheet      find each sample's files and write the sample sheet
eukscape validate   check the sheet and the format of every file
eukscape tally      reduce each sample to a small count table
eukscape merge      combine the tallies into matrices and a per-sample summary
eukscape report     statistics, charts and the report, grouped any way you like
eukscape run        tally, merge and report on one machine
```

They form a pipeline:

```text
metadata.tsv + tool output folders
        │  sheet
        ▼
   samples.tsv ── validate (check before a long run)
        │  tally     (per sample, parallel or as a cluster array)
        ▼
    tallies/  <sample_id>.parquet + .json
        │  merge
        ▼
    merged/   tally_long.parquet, samples.tsv, matrix_*.tsv, ...
        │  report    (any --group-by, re-run freely)
        ▼
    report/   report.html, report.md, dataset/, by_<column>/
```

## Conventions shared by every command

- **Input problems** (a missing file, a bad sample ID, a file in an unsupported format) are printed as one
  `error: ...` message without a Python traceback, and the exit status is 1. Where there are several problems,
  all of them are listed at once.
- **Anything else** (a traceback) is a bug in EukScape. Please report it with the command you ran.
- **Re-running is safe.** `sheet` and `merge` overwrite their output; `tally` skips up-to-date samples; `report`
  replaces the files it wrote before.
- `eukscape --version` prints the version; `eukscape <command> --help` lists every option.

## Options at a glance

| option | commands | default | meaning |
|---|---|---|---|
| `--out` | all but validate | | Output file (`sheet`) or folder. |
| `--jobs N` | tally, run | 1 | Samples tallied in parallel. |
| `--shard K/N` | tally | | Only the K-th of N blocks of sheet rows. |
| `--sample ID` | tally | | Only this sample. Repeatable. |
| `--force` | tally | | Re-tally samples that are up to date. |
| `--protein-groups FILE` | tally, run | | One `sample_id, protein_id, group` table for all samples. |
| `--length-bins` | tally, run | `100,300,1000` | Protein length bin edges (aa). |
| `--exon-bins` | tally, run | `2,4,10` | Exons-per-protein bin edges. |
| `--dbcan-min-tools` | tally, run | 2 | run_dbcan 4 only: tools that must agree on a family. |
| `--allow-missing` | merge | | Merge even if some samples have no tally. |
| `--group-by COL` | report, run | | A sheet column or `protein_group`. Repeatable. |
| `--top N` | report, run | 20 | Features shown per chart and table. |
| `--min-proteins N` | report, run | 100 | Smallest sample or group used for rates and drawn in charts. |
| `--format` | report, run | `svg,pdf` | Chart formats: any of `svg`, `pdf`, `png`. |
