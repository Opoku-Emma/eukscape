# Methods

This page defines the numbers in the EukScape tables and charts.

## Features

A protein counts at most once for each feature.

| feature | definition |
|---|---|
| COG category | each letter of `COG_category`; `KL` counts for both K and L |
| KEGG ortholog (KO) | each KO in `KEGG_ko`, named by its most common `Preferred_name` in the dataset |
| CAZyme family | run_dbcan family without position ranges or subfamilies: `GH5_12` counts as `GH5` (see [Supported formats](formats.md#run_dbcan-4-and-5)) |
| CAZyme class | GH, GT, PL, CE, AA or CBM, from the family name; anything else is `other` |
| length | amino acids, without a trailing `*` |
| exons | the exon count in the MetaEuk header |

## Bins

Each bin includes its lower edge. The default length edges, `100,300,1000`, give `<100`, `100-299`, `300-999` and
`>=1000`. The default exon edges, `2,4,10`, give `1`, `2-3`, `4-9` and `>=10`.

## Rates

For a feature in a group of samples, $n_s$ is the number of proteins with the feature in sample $s$, and $P_s$ is the
number of proteins in that sample.

| column | definition |
|---|---|
| `per_1000` | $1000 \sum_s n_s / \sum_s P_s$ |
| `pct_of_annotated` | $100 \sum_s n_s / \sum_s A_s$, where $A_s$ is the number of proteins with any feature of the same kind |
| `rate_min` ... `rate_max` | minimum, quartiles and maximum of $1000\, n_s / P_s$ across samples with at least `--min-proteins` proteins |
| `prevalence_pct` | percentage of samples with at least one protein with the feature |

## Coverage and yield

| column | definition |
|---|---|
| `pct_eggnog`, `pct_cog`, `pct_ko`, `pct_cazy` | percentage of proteins with an eggNOG hit, COG category, KO or CAZyme family |
| `sample_median_pct_*` | median of the per-sample percentages |
| `proteins_per_mb` | proteins per million bp of input sequence |

## Missing inputs

Samples without eggNOG-mapper output are left out of all COG and KO results, and samples without run_dbcan output are
left out of all CAZyme results, in both the numerator and the denominator. The columns `samples_with_input`,
`samples_with_eggnog` and `samples_with_dbcan` give the number of samples used.

## Combining samples

Groups are calculated from summed counts, so they equal a single calculation over all proteins in the group. Medians of
protein length and exon count can't be calculated this way and are not reported.

## Interpreting the results

- EukScape does not test for significance. Use `samples.tsv` and `matrix_*.tsv` for statistical tests.
- `per_1000` gives large samples more weight. Compare it with `rate_median`, which weighs samples equally.
- Prevalence increases with the number of proteins per sample. Compare groups of similar depth.
- Fragmented assemblies can split one gene into several proteins, which lowers rates per 1,000 proteins.
