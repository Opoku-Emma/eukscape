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

```text
metadata.tsv + tool output folders
        │  sheet
        ▼
   samples.tsv ── validate
        │  tally
        ▼
    tallies/
        │  merge
        ▼
    merged/
        │  report
        ▼
    report/
```

- The exit status is 0 on success and non-zero on an error.
- Problems with the input are printed as `error: ...` messages; see [Troubleshooting](../troubleshooting.md).
- Commands can be re-run safely. `tally` and `run` skip samples already tallied; the others overwrite their output.
