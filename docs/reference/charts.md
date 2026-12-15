# Charts

`eukscape report` draws these charts for the whole dataset and for each grouping. Each chart is saved as a separate
file in every `--format`, and its data are in the TSV tables of the same folder.

The examples are from the synthetic study in the [Quick start](../quickstart.md), grouped by habitat with `--top 10`.

## Annotation coverage

`coverage`: the percentage of proteins with an eggNOG hit, a COG category, a KEGG ortholog and a CAZyme family.

![Annotation coverage by habitat](../images/coverage.png)

## Yield

`yield`: proteins predicted against input sequence, one dot per sample. The line is the median yield. Needs `contigs`
or `input_bp`, and is not drawn for protein groups.

![Proteins predicted against input sequence](../images/yield.png)

## Protein length

`length_distribution`: the share of proteins in each length bin. Set the bins with `--length-bins`.

![Protein length bins by habitat](../images/length_distribution.png)

## Exons per protein

`exon_distribution`: the share of proteins in each exon-count bin. Set the bins with `--exon-bins`.

![Exons per protein by habitat](../images/exon_distribution.png)

## COG categories

`cog_profile`: each category as a percentage of the proteins with a COG category. Category S (function unknown) is
given in a note instead of a bar.

![COG categories by habitat](../images/cog_profile.png)

## KEGG orthologs

`top_kos`: the most common KOs, per 1,000 proteins. Set the number with `--top`.

![Top KEGG orthologs by habitat](../images/top_kos.png)

## CAZyme classes and families

`cazy_classes`: CAZyme classes per 1,000 proteins.

![CAZyme classes by habitat](../images/cazy_classes.png)

`cazy_families`: the most common CAZyme families, per 1,000 proteins. Set the number with `--top`.

![Top CAZyme families by habitat](../images/cazy_families.png)

## Prevalence

`prevalence_ko` and `prevalence_cazy_family`: the percentage of samples with each feature against its rate per 1,000
proteins. The most common features are labelled. Drawn for groups with at least 5 samples.

![CAZyme family prevalence by habitat](../images/prevalence_cazy_family.png)

## Number of groups

- With 5 or more groups, bar charts are split into one panel per group.
- With more than 8 groups, the 7 largest are shown and the rest are combined as `other`.
- Groups with fewer than `--min-proteins` proteins (default 100) are not shown. The report lists them.
