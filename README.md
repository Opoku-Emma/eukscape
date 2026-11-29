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

**Documentation: [eukscape.readthedocs.io](https://eukscape.readthedocs.io)**

> **Status:** pre-release (0.1.0.dev). All commands work and have been tested on real MetaEuk 7, eggNOG-mapper
> 2.1.12 and run_dbcan 5.2.9 output from 300 samples. Command names and output columns may still change before
> 0.1.0.

## Install

Requires Python ≥ 3.10; the only runtime dependencies are `polars` (≥ 1.30) and `matplotlib` (≥ 3.8).

```bash
pip install git+https://github.com/Opoku-Emma/eukscape.git
```

PyPI and bioconda packages are planned for the first release. See
[Installation](https://eukscape.readthedocs.io/en/latest/installation.html) for virtual environments and
development setup.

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
as a cluster array ([Running on a cluster](https://eukscape.readthedocs.io/en/latest/guide/cluster.html)).

## How it works

MetaEuk, eggNOG-mapper and run_dbcan each write one set of files per sample. EukScape splits summarising them into
two steps:

1. **Tally:** each sample becomes a small table of counts, independently, so this step can be spread across a
   cluster.
2. **Merge and report:** the tallies are combined *exactly*: every number is a sum, minimum or maximum, never an
   average of averages. Tables and charts are drawn from the combined counts, for any grouping, in seconds.

Memory is bounded by the largest single sample, not by the size of the dataset. On 300 samples (740,000 proteins),
everything after annotation takes under 2 minutes.

## Requirements on the inputs

- Run eggNOG-mapper and run_dbcan on MetaEuk's predicted protein FASTA without renaming the headers, so protein IDs
  match across the three tools.
- Use eggNOG-mapper 2.1.2 or later, and keep its comment lines (don't use `--no_file_comments`): the last one shows
  the file is complete.
- eggNOG-mapper and dbCAN are optional, per sample. A sample without one is left out of that tool's numbers, never
  counted as zero. Leave the cell blank rather than pointing at an empty file: empty and cut-off files are errors.

run_dbcan 5 shortens protein IDs to 80 characters; EukScape restores them automatically. See
[Preparing the inputs](https://eukscape.readthedocs.io/en/latest/guide/inputs.html).

## Documentation

| | |
|---|---|
| [Quick start](https://eukscape.readthedocs.io/en/latest/quickstart.html) | from tool output to a report, step by step |
| [The sample sheet](https://eukscape.readthedocs.io/en/latest/guide/sample-sheet.html) | how `sheet` matches files to samples; writing a sheet by hand |
| [Grouping](https://eukscape.readthedocs.io/en/latest/guide/grouping.html) | by sample metadata or by protein groups |
| [Commands](https://eukscape.readthedocs.io/en/latest/commands/index.html) | every command and option |
| [Output files](https://eukscape.readthedocs.io/en/latest/reference/outputs.html) | every table and column |
| [Charts](https://eukscape.readthedocs.io/en/latest/reference/charts.html) | every chart and how it adapts to the data |
| [Methods](https://eukscape.readthedocs.io/en/latest/reference/methods.html) | how every number is computed |
| [Supported formats](https://eukscape.readthedocs.io/en/latest/reference/formats.html) | tool versions and how they are detected |
| [Troubleshooting](https://eukscape.readthedocs.io/en/latest/troubleshooting.html) | error messages and fixes |

The documentation sources are in [docs/](docs/); build them locally with `pixi run docs`.

## Citing

If you use EukScape, please cite this repository, and the tools whose output
it summarises (MetaEuk, eggNOG-mapper, dbCAN). See [Citing](https://eukscape.readthedocs.io/en/latest/citing.html)
for the references.

## License

MIT. See [LICENSE](LICENSE).
