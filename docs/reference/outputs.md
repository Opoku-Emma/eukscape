# Output files

Tables are tab-separated with a header row. Percentages run from 0 to 100. A blank cell means the value is not
available. [Methods](methods.md) defines how each value is calculated.

## Tallies

Written by [eukscape tally](../commands/tally.md), one pair of files per sample.

### `<sample_id>.parquet`

| column | content |
|---|---|
| `sample_id` | sample |
| `protein_group` | `(all)` for all proteins, or a protein group |
| `kind` | `stat`, `cog`, `ko`, `ko_name`, `cazy_family`, `cazy_class`, `length_bin` or `exon_bin` |
| `feature` | for example `K00844`, `GH5`, `100-299`, or one of the statistics below |
| `value` | number of proteins with the feature, or the statistic |

| statistic | content |
|---|---|
| `proteins` | proteins in the FASTA |
| `with_eggnog`, `with_cog`, `with_ko`, `with_cazy` | proteins with each annotation; absent if the tool was not run |
| `length_sum`, `length_min`, `length_max` | protein length (aa) |
| `exons_counted` | proteins with an exon count |
| `exons_sum`, `exons_min`, `exons_max` | exons per protein |
| `input_bp` | input sequence (bp) |

### `<sample_id>.json`

The EukScape version, settings, input files and detected formats.

## Merged tables

Written by [eukscape merge](../commands/merge.md).

### `samples.tsv`

One row per sample: `sample_id`, the metadata columns, and

| column | content |
|---|---|
| `proteins` | predicted proteins |
| `input_bp` | input sequence (bp) |
| `proteins_per_mb` | proteins per Mb of input sequence |
| `pct_eggnog`, `pct_cog`, `pct_ko`, `pct_cazy` | % of proteins with each annotation |
| `length_min`, `length_mean`, `length_max` | protein length (aa) |
| `exons_min`, `exons_mean`, `exons_max` | exons per protein |

### `matrix_<kind>.tsv`

Number of proteins with each feature, with samples as rows and features as columns. One file each for `cog`, `ko`,
`cazy_family`, `cazy_class`, `length_bin` and `exon_bin`. Samples without that tool's output are not included. For rates,
divide by `proteins` in `samples.tsv`.

### `ko_names.tsv`

| column | content |
|---|---|
| `ko` | KEGG ortholog |
| `name` | its most common gene name in the dataset |
| `proteins_with_name` | proteins with that name |

### KEGG-Decoder files

`kegg_decoder_input.tsv` lists the KOs in each sample, in the input format of
[KEGG-Decoder](https://github.com/bjtully/BioData/tree/master/KEGGDecoder). Underscores in sample IDs are replaced by
hyphens; `kegg_decoder_samples.tsv` lists the original and new names.

### Other files

- `tally_long.parquet`: all tallies in one table, read by `eukscape report`.
- `merge_info.json`: the samples merged and missing, settings, versions and detected formats.

## Report tables

Written by [eukscape report](../commands/report.md) to `dataset/` and to `by_<column>/` for each grouping. Every group
is included.

### `coverage.tsv`

| column | content |
|---|---|
| `group` | group |
| `samples`, `proteins` | samples and proteins in the group |
| `pct_eggnog`, `pct_cog`, `pct_ko`, `pct_cazy` | % of proteins with each annotation |
| `sample_median_pct_eggnog`, ... | median of the per-sample percentages |
| `samples_with_eggnog`, `samples_with_dbcan` | samples with that tool's output |

### `features_<kind>.tsv`

One row per group and feature, for `cog`, `ko`, `cazy_family` and `cazy_class`.

| column | content |
|---|---|
| `group`, `feature` | group and feature |
| `name` | category, gene or class name |
| `proteins` | proteins with the feature |
| `per_1000` | rate per 1,000 proteins |
| `pct_of_annotated` | % of the proteins with any feature of this kind |
| `samples_present` | samples with the feature |
| `samples_with_input` | samples with the tool's output |
| `prevalence_pct` | % of samples with the feature |
| `samples_rated` | samples with at least `--min-proteins` proteins |
| `rate_min`, `rate_q1`, `rate_median`, `rate_q3`, `rate_max` | distribution of per-sample rates per 1,000 proteins |

### `top_<kind>.tsv`

The rows of `features_<kind>.tsv` for the `--top` features by rate and by prevalence.

### `length_exon_summary.tsv`

| column | content |
|---|---|
| `group`, `proteins` | group and its proteins |
| `length_min`, `length_mean`, `length_max` | protein length (aa) |
| `exons_counted` | proteins with an exon count |
| `exons_min`, `exons_mean`, `exons_max` | exons per protein |

### `length_bins.tsv` and `exon_bins.tsv`

| column | content |
|---|---|
| `group`, `bin` | group and bin |
| `proteins` | proteins in the bin |
| `pct` | % of the group's proteins with a length or exon count |

## Report

- `report.html`: all charts with the main tables, on one page with no external files.
- `report.md`: the same report in Markdown, linking to the chart files.
- The chart files are described in [Charts](charts.md).
