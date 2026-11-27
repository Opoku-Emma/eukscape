# EukScape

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

:::{note}
EukScape is pre-release (0.1.0.dev). All commands work and have been tested on real MetaEuk 7, eggNOG-mapper
2.1.12 and run_dbcan 5.2.9 output from 300 samples. Command names and output columns may still change before 0.1.0.
:::

## Where to start

- New here: {doc}`installation`, then the {doc}`quickstart` walk-through.
- Getting your files ready: {doc}`guide/inputs` and {doc}`guide/sample-sheet`.
- Large studies on a cluster: {doc}`guide/cluster`.
- What a number means: {doc}`reference/methods`.
- What a file contains: {doc}`reference/outputs`.
- Something went wrong: {doc}`troubleshooting`.

```{toctree}
:hidden:
:caption: Getting started

installation
quickstart
```

```{toctree}
:hidden:
:caption: User guide

guide/inputs
guide/sample-sheet
guide/grouping
guide/cluster
```

```{toctree}
:hidden:
:caption: Commands

commands/index
commands/sheet
commands/validate
commands/tally
commands/merge
commands/report
commands/run
```

```{toctree}
:hidden:
:caption: Reference

reference/outputs
reference/charts
reference/methods
reference/formats
performance
troubleshooting
```

```{toctree}
:hidden:
:caption: Project

citing
changelog
```
