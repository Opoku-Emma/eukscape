# EukScape documentation

**Dataset-level summaries of eukaryotic gene predictions and their functional annotations, across hundreds to
thousands of samples.**

EukScape reads the raw output of [MetaEuk](https://github.com/soedinglab/metaeuk),
[eggNOG-mapper](https://github.com/eggnogdb/eggnog-mapper) and [dbCAN](https://github.com/bcb-unl/run_dbcan)
(run_dbcan) for every sample in a study. It writes tables and publication-ready charts that describe the whole
dataset:

- how many proteins were predicted per Mb of input sequence;
- protein length and exon structure;
- what share of proteins were annotated by each tool;
- COG category profiles, KEGG orthologs (KOs) and CAZyme classes and families;
- how all of these differ between groups of samples (site, depth, season, treatment...) or groups of proteins
  (taxon, bin, quality class...).

It does not make per-sample reports and it does not do taxonomy. Groups come from columns you supply, so it works
with any classifier, or none.

```bash
eukscape sheet metadata.tsv --metaeuk runs/ --eggnog runs/ --dbcan runs/ --out samples.tsv
eukscape validate samples.tsv
eukscape run samples.tsv --out results/ --jobs 8 --group-by site
```

Open `results/report/report.html`: every chart and table on one page.

> **Status:** EukScape is pre-release (0.1.0.dev). All commands work and have been tested on real MetaEuk 7,
> eggNOG-mapper 2.1.12 and run_dbcan 5.2.9 output from 300 samples. Command names and output columns may still
> change before 0.1.0.

## Where to start

- New here: [Installation](installation.md), then the [Quick start](quickstart.md) walk-through.
- Getting your files ready: [Preparing the inputs](guide/inputs.md) and [The sample sheet](guide/sample-sheet.md).
- Large studies on a cluster: [Running on a cluster](guide/cluster.md).
- What a number means: [How the numbers are computed](reference/methods.md).
- What a file contains: [Output files](reference/outputs.md).
- Something went wrong: [Troubleshooting](troubleshooting.md).

## Contents

**Getting started**

- [Installation](installation.md)
- [Quick start](quickstart.md)

**User guide**

- [Preparing the inputs](guide/inputs.md): what each tool contributes and how to run them
- [The sample sheet](guide/sample-sheet.md): how `eukscape sheet` finds each sample's files
- [Grouping samples and proteins](guide/grouping.md): by sample metadata or by protein groups
- [Running on a cluster](guide/cluster.md): `tally` as a job array

**Commands**

- [Commands overview](commands/index.md): the pipeline and the options shared by every command
- [`sheet`](commands/sheet.md), [`validate`](commands/validate.md), [`tally`](commands/tally.md),
  [`merge`](commands/merge.md), [`report`](commands/report.md), [`run`](commands/run.md)

**Reference**

- [Output files](reference/outputs.md): every table and column
- [Charts](reference/charts.md): every chart and how it adapts to the data
- [How the numbers are computed](reference/methods.md)
- [Supported input formats](reference/formats.md)
- [Performance](performance.md)
- [Troubleshooting](troubleshooting.md)

**Project**

- [Citing](citing.md)
- [Changelog](changelog.md)
