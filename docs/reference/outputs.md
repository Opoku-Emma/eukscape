# Output files

Every file EukScape writes, and every column in it. Tables are tab-separated with a header row. Percentages are
0–100. Blank cells mean "not available" (for example `pct_cazy` for a sample without run_dbcan output).

## Tallies (`tally`)

### `<sample_id>.parquet`

One row per count, in long form:

| column | type | content |
|---|---|---|
| `sample_id` | text | the sample |
| `protein_group` | text | `(all)` for all proteins; with protein groups, also one set of rows per group (and `(none)`) |
| `kind` | text | `stat`, `cog`, `ko`, `ko_name`, `cazy_family`, `cazy_class`, `length_bin`, `exon_bin` |
| `feature` | text | e.g. `K00844`, `GH5`, `100-299`, or the name of a `stat` |
| `value` | integer | proteins with the feature; for `stat`, the statistic |

The `stat` features:

| feature | meaning | merges by |
|---|---|---|
| `proteins` | proteins in the FASTA | sum |
| `with_eggnog` | proteins with a row in the eggNOG-mapper file | sum |
| `with_cog`, `with_ko` | proteins with at least one COG category / KO | sum |
| `with_cazy` | proteins with at least one CAZy family | sum |
| `length_sum`, `length_min`, `length_max` | protein length (aa) | sum, min, max |
| `exons_counted` | proteins whose header gave an exon count | sum |
| `exons_sum`, `exons_min`, `exons_max` | exons per protein | sum, min, max |
| `input_bp` | bp of input sequence (`(all)` rows only) | sum |

A tool that was not run for the sample leaves its rows out entirely: no `with_eggnog` row at all, rather than a 0.
That is how every later step tells "not run" from "no hits".

`ko_name` rows count, per KO and gene name (`K00844:HK`), how many proteins eggNOG-mapper gave that
`Preferred_name`; `merge` uses them to name each KO.

### `<sample_id>.json`

What the tally was made from: the EukScape version, the settings (`length_edges`, `exon_edges`,
`dbcan_min_tools`), each input file's path, size and modification time, the formats detected, and the counts
`proteins`, `proteins_without_exons`, `eggnog_proteins` and `dbcan_ids_restored`. `tally` uses it to decide whether
a sample is up to date; it is also a provenance record.

## Merged tables (`merge`)

### `samples.tsv`

One row per sample: `sample_id`, every metadata column from the sample sheet, then

| column | meaning |
|---|---|
| `proteins` | predicted proteins |
| `input_bp` | bp of input sequence (from the sheet, or counted from `contigs`) |
| `proteins_per_mb` | proteins / (input_bp / 10⁶) |
| `pct_eggnog`, `pct_cog`, `pct_ko`, `pct_cazy` | % of the sample's proteins with an eggNOG row / COG / KO / CAZy family (blank if that tool was not run) |
| `length_min`, `length_mean`, `length_max` | protein length (aa) |
| `exons_min`, `exons_mean`, `exons_max` | exons per protein, over proteins with an exon count |

### `matrix_<kind>.tsv`

Sample × feature counts (proteins with the feature) for all proteins, one row per sample, one column per feature:
`matrix_cog.tsv`, `matrix_ko.tsv`, `matrix_cazy_family.tsv`, `matrix_cazy_class.tsv`, `matrix_length_bin.tsv`,
`matrix_exon_bin.tsv`. Ready for ordination, diversity or differential-abundance tools. Divide by `proteins` in
`samples.tsv` for rates.

### `ko_names.tsv`

| column | meaning |
|---|---|
| `ko` | KEGG ortholog |
| `name` | the `Preferred_name` eggNOG-mapper gave most often to proteins with this KO, across the dataset |
| `proteins_with_name` | how many proteins carried that name |

### `kegg_decoder_input.tsv` and `kegg_decoder_samples.tsv`

KO presence per sample in [KEGG-Decoder](https://github.com/bjtully/BioData/tree/master/KEGGDecoder)'s input
format: one `<sample>_x<TAB>KO` line per sample and KO present. KEGG-Decoder splits genome names at `_`, so any `_`
in a sample ID is replaced by `-`; `kegg_decoder_samples.tsv` maps each `sample_id` to the name used.

### `tally_long.parquet` and `merge_info.json`

`tally_long.parquet` is all tallies stacked (the tally format above); `report` reads it. `merge_info.json` records
the samples in the sheet, merged and missing, EukScape versions, settings, the formats detected and how many
samples had each, the matrices written, and the total number of proteins.

## Report tables (`report`)

Each of `dataset/` and `by_<column>/` holds the same tables, with one block of rows per group. All groups are kept,
however small.

### `coverage.tsv`

| column | meaning |
|---|---|
| `group` | the group |
| `samples`, `proteins` | samples and proteins in the group |
| `pct_eggnog`, `pct_cog`, `pct_ko`, `pct_cazy` | pooled %: proteins with the annotation / proteins, over the samples that had that tool's output |
| `sample_median_pct_<x>` | the median across those samples of each sample's own % |
| `samples_with_eggnog`, `samples_with_dbcan` | how many samples had that tool's output |

### `features_<kind>.tsv`

For `cog`, `ko`, `cazy_family` and `cazy_class`, one row per group and feature present:

| column | meaning |
|---|---|
| `group`, `feature` | |
| `name` | COG category name, KO gene name, or CAZy class name (blank where none) |
| `proteins` | proteins with the feature, summed over the group |
| `per_1000` | pooled rate: 1000 × proteins / proteins of the samples that had the input |
| `pct_of_annotated` | proteins with this feature as % of the group's proteins with any feature of this kind (e.g. % of COG-assigned proteins) |
| `samples_present` | samples with at least one such protein |
| `samples_with_input` | samples that had the tool's output |
| `prevalence_pct` | 100 × samples_present / samples_with_input |
| `samples_rated` | samples with at least `--min-proteins` proteins, used for the spread |
| `rate_min`, `rate_q1`, `rate_median`, `rate_q3`, `rate_max` | spread of per-sample rates (per 1,000) across the rated samples |

See [How the numbers are computed](methods.md) for how each is computed.

### `top_<kind>.tsv`

The rows of `features_<kind>.tsv` for the top `--top` features by `per_1000` in any group, plus the top
`--top` by `prevalence_pct`.

### `length_exon_summary.tsv`

| column | meaning |
|---|---|
| `group`, `proteins` | |
| `length_min`, `length_mean`, `length_max` | protein length (aa) |
| `exons_counted` | proteins with an exon count |
| `exons_min`, `exons_mean`, `exons_max` | exons per protein |

### `length_bins.tsv`, `exon_bins.tsv`

| column | meaning |
|---|---|
| `group`, `bin` | bins in order, e.g. `<100`, `100-299`, `300-999`, `>=1000` |
| `proteins` | proteins in the bin |
| `pct` | % of the group's binned proteins |

## Report files

- `report.html`: one self-contained page (SVG charts inlined, no external files), with every section's tables and
  charts.
- `report.md`: the same as Markdown, linking to the SVG (or PNG) files.
- One file per chart per format; see [Charts](charts.md).
