# Grouping samples and proteins

`--group-by` splits every table and chart by a sample metadata column, or by groups of proteins. It can be repeated,
and each grouping gets its own folder in the report.

## By sample

Use any metadata column of the sample sheet:

```bash
eukscape report merged/ --out report/ --group-by site --group-by season
```

- Samples with a blank value are grouped as `(no value)`.
- Each distinct number is its own group. To group a numeric column such as depth, add a column with the ranges.
- To use a new column, add it to the sample sheet and run [eukscape merge](../commands/merge.md) again.

## By protein

To compare proteins by taxon, bin or any other class, give a table of protein IDs and groups. Either add a
`protein_groups` column to the sample sheet, pointing to one file per sample:

```text
protein_id	group
EXREF5194270003|NODE_17_length_42150_cov_8.2|+|144|5.2e-33|2|1602|2377|...	Fungi
K6YIJ6|NODE_1529_length_12181_cov_6.2|+|518|1.4e-145|1|3693|4946|...	Bacteria
```

or give one file for all samples, with an extra `sample_id` column:

```bash
eukscape tally samples.tsv --out tallies/ --protein-groups groups.tsv
```

Then merge, and group by `protein_group`:

```bash
eukscape merge samples.tsv --tallies tallies/ --out merged/
eukscape report merged/ --out report/ --group-by protein_group
```

- Protein IDs must match the MetaEuk FASTA, and a protein can have only one group per sample.
- Proteins not in the table are grouped as `(none)`.
- After changing the groups, run `tally` and `merge` again.
- For thousands of samples, one file per sample is faster.

## Small groups and many groups

The tables include every group. In the charts:

- Groups with fewer than `--min-proteins` proteins (default 100) are left out.
- With more than 8 groups, the 7 largest are shown and the rest are combined as `other`.
