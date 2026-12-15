# EukScape

Dataset-level summaries of eukaryotic gene predictions and their functional annotations, across hundreds to
thousands of samples.

EukScape reads the raw output of **MetaEuk**, **eggNOG-mapper** and **dbCAN** (run_dbcan) for every sample in
a study. It writes tables and publication-ready charts that describe the whole dataset:

- how many proteins were predicted per Mb of input sequence;
- protein length and exon structure;
- what share of proteins were annotated;
- COG category profiles, KEGG orthologs (KOs) and CAZyme classes and families.

Every summary can be split by any sample metadata you supply (site, depth, season, treatment, habitat...) or by a
protein-level grouping you supply (taxon, bin, quality class...).

It does not make per-sample reports, and it does not do taxonomy. Groups come from your own columns, so it works
with any classifier or none.

**Documentation: [docs/](docs/README.md)**

## Install

Requires Python ≥ 3.10 (check with `python3 --version`; on a cluster you may need to load a newer Python first).
The only runtime dependencies are `polars` (≥ 1.30) and `matplotlib` (≥ 3.8).

```bash
pip install git+https://github.com/Opoku-Emma/eukscape.git
```

That installs the `eukscape` command only. To also get the example study in `examples/data/` (and the docs and
tests), clone the repository and install from it:

```bash
git clone https://github.com/Opoku-Emma/eukscape.git
cd eukscape
pip install .
```

See [Installation](docs/installation.md) for virtual environments and development setup.

## Quick start

```bash
# metadata.tsv: a sample_id column plus any metadata (site, depth, ...)
eukscape sheet metadata.tsv --metaeuk runs/ --eggnog runs/ --dbcan runs/ --out samples.tsv
eukscape validate samples.tsv
eukscape run samples.tsv --out results/ --jobs 8 --group-by site
```

1. `sheet` finds each sample's files in the tools' output folders and writes the sample sheet.
2. `validate` checks every file's format in seconds, before a long run.
3. `run` tallies each sample, merges the tallies exactly, and draws the report.

Open `results/report/report.html` to see every chart and table on one page. For large studies, run the `tally` step
as a cluster array ([Running on a cluster](docs/guide/cluster.md)).

**Try it first** on the synthetic study in [examples/data/](examples/data/README.md): 100 samples from three habitats, with
MetaEuk, eggNOG-mapper and run_dbcan output in their real formats. It runs in under a minute:

```bash
cd examples/data
eukscape sheet metadata.tsv --metaeuk runs --eggnog runs --dbcan runs --out samples.tsv
eukscape validate samples.tsv
eukscape run samples.tsv --out results --jobs 4 --group-by habitat
```

## How it works

MetaEuk, eggNOG-mapper and run_dbcan each write one set of files per sample. EukScape splits summarising them into
two steps:

1. **Tally:** each sample becomes a small table of counts, independently, so this step can be spread across a
   cluster.
2. **Merge and report:** the tallies are combined *exactly*: every number is a sum, minimum or maximum, never an
   average of averages. Tables and charts are drawn from the combined counts, for any grouping, in seconds.

Memory is bounded by the largest single sample, not by the size of the dataset. On 300 samples (740,000 proteins),
everything after annotation takes about 5 minutes on one core, under 2 minutes with `--jobs 4`.

## Requirements on the inputs

- Run eggNOG-mapper and run_dbcan on MetaEuk's predicted protein FASTA without renaming the headers, so protein IDs
  match across the three tools.
- Use eggNOG-mapper 2.1.2 or later, and keep its comment lines (don't use `--no_file_comments`): the last one shows
  the file is complete.
- eggNOG-mapper and dbCAN are optional, per sample. A sample without one is left out of that tool's numbers, never
  counted as zero. Leave the cell blank rather than pointing at an empty file: empty and cut-off files are errors.

run_dbcan 5 shortens protein IDs to 80 characters; EukScape restores them automatically. See
[Preparing the inputs](docs/guide/inputs.md).

## Documentation

| | |
|---|---|
| [Quick start](docs/quickstart.md) | from tool output to a report, step by step |
| [The sample sheet](docs/guide/sample-sheet.md) | how `sheet` matches files to samples; writing a sheet by hand |
| [Grouping](docs/guide/grouping.md) | by sample metadata or by protein groups |
| [Commands](docs/commands/index.md) | every command and option |
| [Output files](docs/reference/outputs.md) | every table and column |
| [Charts](docs/reference/charts.md) | every chart and how it adapts to the data |
| [Methods](docs/reference/methods.md) | how every number is computed |
| [Supported formats](docs/reference/formats.md) | tool versions and how they are detected |
| [Troubleshooting](docs/troubleshooting.md) | error messages and fixes |

The pages in [docs/](docs/README.md) read directly on GitHub; `pixi run docs` builds the same pages as a website.

## Citing

If you use EukScape, please cite this repository and the tools whose output it summarises (MetaEuk, eggNOG-mapper,
dbCAN). See [Citing](docs/citing.md) for the references.

## License

MIT. See [LICENSE](LICENSE).
