# Quick start

This walk-through takes a study from tool output to a finished report. It assumes MetaEuk has been run on every
sample and, optionally, eggNOG-mapper and run_dbcan on MetaEuk's predicted proteins (see [Preparing the inputs](guide/inputs.md)).

## Try it on the example study

The repository ships a synthetic study in `examples/data/`: 100 samples from three habitats, with MetaEuk,
eggNOG-mapper and run_dbcan output in their real formats (see its
[README](https://github.com/Opoku-Emma/eukscape/tree/main/examples/data)). It runs in under a minute and is the quickest way to see every step below:

```bash
cd examples/data
eukscape sheet metadata.tsv --metaeuk runs --eggnog runs --dbcan runs --out samples.tsv
eukscape validate samples.tsv
eukscape run samples.tsv --out results --jobs 4 --group-by habitat
```

The rest of this page does the same with your own data.

## 1. Describe your samples

Write a tab-separated metadata file with a `sample_id` column and any columns you might want to compare samples by:

```text
sample_id	site	depth_m	season
S1	coastal	5	summer
S2	coastal	50	winter
S3	open_ocean	200	summer
```

Sample IDs may contain letters, digits, `.`, `-` and `_`. They must match the names your tools' output is filed
under (a folder called `S1`, or files starting with `S1.`, `S1_` or `S1-`).

## 2. Build the sample sheet

Point `eukscape sheet` at the folders holding each tool's output. They can be the same folder:

```bash
eukscape sheet metadata.tsv --out samples.tsv \
    --metaeuk runs/ --eggnog runs/ --dbcan runs/ --contigs assemblies/
```

```text
Wrote samples.tsv: 3 samples
  metaeuk_fasta        3 found  [search]
  eggnog               3 found  [search]
  dbcan                2 found, 1 blank (not run)  [search]
  contigs              3 found  [search]
Next: eukscape validate samples.tsv
```

`samples.tsv` now lists every sample's files plus your metadata. A blank cell means that tool was not run for that
sample; EukScape leaves the sample out of that tool's numbers rather than counting it as zero. See
[The sample sheet](guide/sample-sheet.md) for how files are matched and what to do when a layout is unusual.

## 3. Check the files

```bash
eukscape validate samples.tsv
```

```text
3 samples in samples.tsv
        3  MetaEuk FASTA, MetaEuk headers
        3  eggNOG-mapper 2.1
        2  run_dbcan 5
        1  run_dbcan: not given
```

`validate` reads only the first lines of every file, so it takes seconds even for thousands of samples. Fix any
`problem:` lines before going on.

## 4. Run everything

On one machine:

```bash
eukscape run samples.tsv --out results/ --jobs 8 --group-by site --group-by season
```

This runs [eukscape tally](commands/tally.md) (8 samples at a time), [eukscape merge](commands/merge.md) and [eukscape report](commands/report.md). For
hundreds or thousands of samples, run `tally` as a cluster array instead ([Running on a cluster](guide/cluster.md)).

## 5. Look at the results

```text
results/
├── tallies/            one small count table per sample
├── merged/             sample × feature matrices and a per-sample summary
└── report/
    ├── report.html     every chart and table on one page
    ├── report.md
    ├── dataset/        all samples as one group
    ├── by_site/        the same tables and charts, split by site
    └── by_season/
```

Start with `report/report.html`. Each folder also holds the TSV tables behind its charts, for your own analyses.
[Output files](reference/outputs.md) describes every file and column, and [Charts](reference/charts.md) every chart.

## 6. Change the grouping

Grouping happens only in `report`, so you can regroup in seconds without re-reading any tool output:

```bash
eukscape report results/merged/ --out results/report/ --group-by depth_zone
```

To add a new grouping column, add it to `samples.tsv`, re-run `merge` (seconds) and then `report`. To group
proteins rather than samples, see [Grouping samples and proteins](guide/grouping.md).
