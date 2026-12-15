# EukScape documentation

EukScape summarises the output of [MetaEuk](https://github.com/soedinglab/metaeuk),
[eggNOG-mapper](https://github.com/eggnogdb/eggnog-mapper) and [dbCAN](https://github.com/bcb-unl/run_dbcan) across
hundreds to thousands of samples. It writes tables, publication-ready charts and an HTML report, for the whole dataset
and for any grouping of samples or proteins.

![CAZyme classes per 1,000 proteins in three habitats](images/cazy_classes.png)

```bash
pip install git+https://github.com/Opoku-Emma/eukscape.git

eukscape sheet metadata.tsv --metaeuk runs/ --eggnog runs/ --dbcan runs/ --out samples.tsv
eukscape validate samples.tsv
eukscape run samples.tsv --out results/ --jobs 8 --group-by site
```

**Getting started**

- [Installation](installation.md)
- [Quick start](quickstart.md)

**User guide**

- [Preparing the inputs](guide/inputs.md)
- [The sample sheet](guide/sample-sheet.md)
- [Grouping samples and proteins](guide/grouping.md)
- [Running on a cluster](guide/cluster.md)

**Commands**

- [Overview](commands/index.md)
- [`sheet`](commands/sheet.md), [`validate`](commands/validate.md), [`tally`](commands/tally.md),
  [`merge`](commands/merge.md), [`report`](commands/report.md), [`run`](commands/run.md)

**Reference**

- [Output files](reference/outputs.md)
- [Charts](reference/charts.md)
- [Methods](reference/methods.md)
- [Supported formats](reference/formats.md)
- [Troubleshooting](troubleshooting.md)

**Project**

- [Citing](citing.md)
- [Changelog](changelog.md)
