# eukscape report

Computes the statistics and draws the tables, charts and report, for the whole dataset and for each grouping you
ask for.

```bash
eukscape report merged/ --out report/ --group-by site --group-by protein_group --format svg,pdf,png
```

## Usage

<!-- usage: report (written by docs/update_embeds.py from `eukscape report --help`; do not edit by hand) -->
```text
usage: eukscape report [-h] --out OUT [--group-by GROUP_BY] [--top TOP]
                       [--min-proteins MIN_PROTEINS] [--format FORMAT]
                       merged

positional arguments:
  merged                folder written by merge

options:
  -h, --help            show this help message and exit
  --out OUT             folder for the report, tables and charts
  --group-by GROUP_BY   sample column or protein_group; repeatable
  --top TOP             features shown per chart and table (default: 20)
  --min-proteins MIN_PROTEINS
                        smallest sample or group used for rates and drawn in charts (default: 100)
  --format FORMAT       chart formats, comma-separated, from svg, pdf, png (default: svg,pdf)
```
<!-- /usage -->

## What it does

For the whole dataset (`dataset/`) and then for each `--group-by` (`by_<column>/`):

1. Assigns every sample (or every protein group) to a group.
2. Computes the tables: coverage, features of each kind, top features, length and exon summaries and bins.
3. Draws the charts, choosing their form from the number of groups and samples.
4. Adds a section to the report.

Finally it writes `report.md` and `report.html`.

`report` only reads `merged/`, so it is fast and can be re-run freely with other groupings or options.

## Options in detail

**`--group-by COL`**

A sample sheet column (any metadata column) or `protein_group`. Repeatable; each gets its own folder. A column
name with characters other than letters, digits, `.`, `_`, `-` is sanitised for the folder name.

**`--top N`**

How many features the "top" tables and charts show (default 20). Top features are those with the highest rate in
any group, plus (for the tables) the highest prevalence.

**`--min-proteins N`**

The smallest sample or group whose rates are trusted (default 100). It is used three ways:
- per-sample rate quantiles (`rate_min` ... `rate_max`) use only samples with at least N proteins;
- groups with fewer proteins are left out of the charts (the tables keep them, and the report names them);
- per-sample heatmaps show only samples with at least N proteins.

In a sample with 20 proteins, one protein is 50 per 1,000; such rates swamp everything else.

**`--format`**

Comma-separated chart formats: `svg`, `pdf`, `png` (default `svg,pdf`). SVG keeps text as text and is what
`report.html` embeds; PDF embeds fonts for journals; PNG is for quick viewing.

## Output

```text
report/
├── report.html          every chart and table on one self-contained page
├── report.md            the same report as Markdown, with links to the SVGs
├── dataset/             all samples as one group
│   ├── coverage.tsv, features_<kind>.tsv, top_<kind>.tsv, ...
│   └── coverage.svg, cog_profile.svg, heatmap_ko.svg, ...
└── by_<column>/         the same, split by that column
```

The tables and charts are described in [Output files](../reference/outputs.md) and [Charts](../reference/charts.md).

`report.html` has no external dependencies: the SVGs are inlined, so it can be emailed or archived as one file.

## Re-running into the same folder

Before writing a folder, `report` deletes the `.tsv`, `.svg`, `.pdf` and `.png` files already in it. A chart not
drawn this time (too few samples, a format you no longer ask for) cannot survive from an earlier run and look
current. Other files you put there are kept.

A `by_<column>/` folder from a grouping you no longer ask for is left as it is; delete it yourself if you don't
need it.

## Errors

| message | cause | fix |
|---|---|---|
| `no tally_long.parquet; run merge first` | wrong folder, or merge not run | point at the `merge` output |
| `--group-by X: not a sample sheet column` | typo, or column added after merging | check the name; re-run `merge` after editing the sheet |
| `--group-by protein_group: the tallies have no protein groups` | no `protein_groups` given at tally time | add them and re-tally |
| `--format: jpg not supported` | unknown format | use `svg`, `pdf` or `png` |

## Exit status

0 on success; 1 on any of the errors above.
