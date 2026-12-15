# How the numbers are computed

This page defines every number EukScape reports, so results can be described in a methods section and reproduced.

## Design: tally, then merge exactly

Each sample is reduced to counts ([Output files](outputs.md)). Every count combines across samples by an exact rule: a sum, a
minimum or a maximum. Means are computed at the end as sum ÷ count. So any grouping of samples, or pooling of
groups into `other`, gives exactly the numbers you would get from one pass over all the proteins in those samples.

The one thing that does not combine exactly is a median of per-protein values (such as the median protein length
of a group): it would need every protein's value. EukScape therefore reports protein length and exon counts as
minimum, mean and maximum plus binned distributions, and never as medians. Medians and quartiles it does report are
*across samples* (one value per sample), which are exact.

## Features of a protein

A protein counts at most once per feature.

**COG categories**

Each letter of eggNOG-mapper's `COG_category` (`KL` counts once for K and once for L). `-` or blank means none.

**KEGG orthologs**

`KEGG_ko` split on commas, with the `ko:` prefix removed. A KO's name is the `Preferred_name` most often given to
proteins with that KO across the whole dataset (ties broken alphabetically).

**CAZy families**

run_dbcan 5: the `Recommend Results` column, split on `|`. run_dbcan 4: a family is kept when at least
`--dbcan-min-tools` (default 2) of the tool columns report that family. This per-family vote is stricter than
run_dbcan's own rule (a protein found by two tools, families from the HMM and dbCAN-sub hits), so for
multi-domain proteins v4 and v5 samples can differ. Names are folded to the
family: position ranges `(10-250)` and `.hmm` dropped, subfamilies (`GH5_12` → `GH5`) and eCAMI subfamilies
(`_e12`) dropped, and every `GT2_*` folded to `GT2`, as run_dbcan does.

**CAZy classes**

The family's prefix if it is GH, GT, PL, CE, AA or CBM; otherwise `other` (cohesins, dockerins, SLH...).

**Length**

Sequence length in amino acids, a trailing `*` not counted.

**Exons**

Field 6 of the MetaEuk header, when the header has its full layout ([Preparing the inputs](../guide/inputs.md)).

## Bins

Bin edges are inclusive on the left. Length edges `100,300,1000` give `<100`, `100-299`, `300-999`, `>=1000` aa;
exon edges `2,4,10` give `1`, `2-3`, `4-9`, `>=10`. Shares are % of the group's proteins that have a value
(all proteins for length, `exons_counted` for exons).

The default exon edges are a judgement about fungal gene structure, not taken from a reference:

| bin | why it is separate |
|---|---|
| `1` | Single- against multi-exon is the clearest split in fungi: yeasts and many marine fungi are mostly intronless, filamentous fungi are not. Genes cut at a contig edge also often come out as one exon. |
| `2-3` | The typical fungal gene: most fungal genomes average about one or two introns per gene, so this bin usually holds the largest share. |
| `4-9` | Intron-rich genes, common in some filamentous fungi. |
| `>=10` | Rare in fungi. A large share points to intron-rich eukaryotes (some protists, animals) in the sample, or to MetaEuk merging neighbouring genes. |

Four bins keep the 100 % bars readable, and the edges roughly double, which suits a count with a long right tail.
For other organisms or a finer split, pass your own edges, e.g. `--exon-bins 2,3,5,10` to `tally`; every tally in a
study must use the same edges.

## Rates per 1,000 proteins

For feature *f* in group *g*, let *n* be the number of proteins with *f* and *P* the number of proteins, in each
sample *s* of the group that had the relevant tool's output (eggNOG-mapper for COG and KO; run_dbcan for CAZy).

**Pooled rate (`per_1000`)**

$1000 \cdot \sum_s n_s \,/\, \sum_s P_s$. This is the rate in the group's proteins taken together, so large
samples weigh more. It is the default measure in tables and charts.

**Share of annotated (`pct_of_annotated`)**

$100 \cdot \sum_s n_s \,/\, \sum_s A_s$, where *A* is the number of proteins with any feature of that kind (any
COG category, any KO, any CAZy family). For COG this is the classic "% of COG-assigned proteins" profile.

**Per-sample rates and their spread (`rate_min` ... `rate_max`)**

Each sample's own rate $1000 \cdot n_s / P_s$, then the minimum, first quartile, median, third quartile and
maximum across the group's samples with $P_s \ge$ `--min-proteins`. Samples where the feature is absent count as
0. Quantiles use linear interpolation (numpy's default). They are computed from the sorted nonzero rates plus the
number of zero-rate samples, which is exact without building the full samples × features grid.

**Prevalence (`prevalence_pct`)**

The % of the group's samples (with that tool's output) that have at least one protein with the feature.
Prevalence depends on sequencing and assembly depth: a feature is more likely to be found in a sample with more
proteins. Read it next to the number of proteins per sample.

## Annotation coverage

**Pooled coverage (`pct_eggnog`, `pct_cog`, `pct_ko`, `pct_cazy`)**

$100 \cdot \sum_s a_s \,/\, \sum_s P_s$ over the samples that had the tool's output, where *a* is the number of
proteins with an eggNOG-mapper row, a COG category, a KO or a CAZy family.

**Median coverage (`sample_median_pct_*`)**

The median, across the same samples, of each sample's own percentage.

## Not run is not zero

A sample without eggNOG-mapper output is left out of every eggNOG-derived number, numerator *and* denominator. A
sample without run_dbcan output is left out of every CAZy number. Otherwise a study where dbCAN was run on half the
samples would show half the true CAZyme rate. The number of samples behind each number is always reported
(`samples_with_input`, `samples_with_eggnog`, `samples_with_dbcan`).

## Yield

**Proteins per Mb (`proteins_per_mb`)**

$P \,/\, (\text{input bp} / 10^6)$ per sample. The yield chart's line is the median of this across the samples
shown.

## Groups

- A sample grouping uses the `(all)` counts of each sample; a protein grouping uses the per-group counts, so one
  sample contributes to several groups.
- Pooling groups into `other` sums their counts (and takes min/max of min/max statistics) before computing rates.
- Groups are ordered by protein count, largest first, with `other`, `(no value)` and `(none)` last.

## What the report cannot tell you

The report describes the dataset; it does not test it.

- **No statistical tests.** Differences between groups are not tested for significance. Use the per-sample tables
  (`samples.tsv`, `matrix_*.tsv`) with a method suited to your design, for example a compositional or mixed model.
- **Pooled rates can be carried by a few samples.** A group's pooled rate weighs each sample by its protein count.
  When one sample holds a large share of a group's proteins, the report says so, and that group's rates mostly
  describe that sample. The per-sample median (`rate_median`) is less affected.
- **Rates depend on more than biology.** Annotation coverage differs between groups (a group with fewer annotated
  proteins shows lower rates for every feature), and a gene split across contigs is predicted as several proteins,
  so fragmented assemblies inflate protein counts and lower every rate per 1,000 proteins.
- **Prevalence depends on depth.** A feature is more likely to be found in a sample with more proteins; compare
  prevalence only between groups with similar protein counts per sample.
