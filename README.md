# EukScape

EukScape summarises the output of [MetaEuk](https://github.com/soedinglab/metaeuk),
[eggNOG-mapper](https://github.com/eggnogdb/eggnog-mapper) and [dbCAN](https://github.com/bcb-unl/run_dbcan) across
hundreds to thousands of samples. It writes tables, publication-ready charts and an HTML report, for the whole dataset
and for any grouping of samples or proteins.

![CAZyme classes per 1,000 proteins in three habitats](docs/images/cazy_classes.png)

*CAZyme classes by habitat, from the synthetic example study.*

## Features

- Proteins predicted per Mb of sequence, protein length and exons per protein
- Annotation coverage, COG categories, KEGG orthologs and CAZyme families
- Comparison by any sample metadata (site, depth, season...) or protein group (taxon, bin...)
- Sample × feature matrices for downstream statistics, and KEGG-Decoder input
- Cluster array support for large studies

## Installation

Requires Python 3.10 or later.

```bash
pip install git+https://github.com/Opoku-Emma/eukscape.git
```

## Usage

```bash
eukscape sheet metadata.tsv --metaeuk runs/ --eggnog runs/ --dbcan runs/ --out samples.tsv
eukscape validate samples.tsv
eukscape run samples.tsv --out results/ --jobs 8 --group-by site
```

`metadata.tsv` is a tab-separated file with a `sample_id` column and any metadata columns. The report is written to
`results/report/report.html`.

The [Quick start](docs/quickstart.md) runs these commands on the example study in [examples/data/](examples/data/README.md).

## Documentation

- [Installation](docs/installation.md) and [Quick start](docs/quickstart.md)
- [Preparing the inputs](docs/guide/inputs.md) and [the sample sheet](docs/guide/sample-sheet.md)
- [Commands](docs/commands/index.md)
- [Output files](docs/reference/outputs.md), [charts](docs/reference/charts.md) and [methods](docs/reference/methods.md)
- [Troubleshooting](docs/troubleshooting.md)

All pages are listed in [docs/](docs/README.md). Report bugs and request features on the
[issue tracker](https://github.com/Opoku-Emma/eukscape/issues).

## Citation

See [Citing](docs/citing.md).

## License

[MIT](LICENSE)
