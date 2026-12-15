# Grouping samples and proteins

Every table and chart EukScape draws can be split into groups. There are two kinds, and they answer different
questions.

| grouping | comes from | answers | example |
|---|---|---|---|
| **samples** | a column of the sample sheet | how do sites, depths, seasons... differ? | `--group-by site` |
| **proteins** | a `protein_id → group` table | how do kinds of protein differ, across the whole study? | `--group-by protein_group` |

Grouping happens only in [eukscape report](../commands/report.md), from the merged counts. Changing it never re-reads any tool
output.

## Grouping samples

Any column of the sample sheet that is not a file path can be used:

```bash
eukscape report merged/ --out report/ --group-by site --group-by season
```

Each `--group-by` gets its own folder (`report/by_site/`, `report/by_season/`) with the full set of tables and
charts, split by that column. `report/dataset/` always treats all samples as one group.

- Samples with a blank value are grouped as `(no value)`.
- Numeric columns are grouped by their exact values. To group depths into zones, add a column (`depth_zone`) with
  the zones you want.
- To use a column added after merging, add it to the sample sheet and re-run [eukscape merge](../commands/merge.md) (seconds;
  it does not re-tally).

## Grouping proteins

To compare kinds of proteins (for example by taxonomic assignment, by metagenome bin, or by a confidence class from
your own filtering), give EukScape a table mapping protein IDs to groups. EukScape does not assign these groups
itself, so any classifier works.

Either add a `protein_groups` column to the sample sheet, one file per sample:

```text
protein_id	group
EXREF5194270003|NODE_17_length_42150_cov_8.2|+|144|5.2e-33|2|1602|2377|...	Fungi
K6YIJ6|NODE_1529_length_12181_cov_6.2|+|518|1.4e-145|1|3693|4946|...	Bacteria
```

or pass one file for the whole study to `tally` with `--protein-groups groups.tsv`:

```text
sample_id	protein_id	group
S1	EXREF5194270003|NODE_17_length_42150_cov_8.2|+|144|...	Fungi
S2	...
```

Then report with:

```bash
eukscape report merged/ --out report/ --group-by protein_group
```

### Rules

- Protein groups are counted at tally time. Adding or changing them means re-running `tally` for the samples
  affected (it re-tallies samples whose groups file changed and skips the rest).
- A protein missing from the table goes to the group `(none)`.
- A protein with two groups in one sample is an error.
- A table that names a protein not in the sample's FASTA is an error: it nearly always means the wrong file was
  paired with the sample.
- The names `(all)` and `(none)` are reserved.
- For thousands of samples, prefer the per-sample column: with `--protein-groups`, every tally job reads the whole
  file.

### What changes when proteins are grouped

Protein groups mix inside samples, so charts that show one dot or one column per sample (the yield chart and the
per-sample heatmaps) are not drawn for `protein_group`. Group-level tables and charts are. Prevalence then means
"the share of samples in which this group of proteins has the feature".

## Many groups, small groups

Tables always keep every group. Charts adapt:

- **Small groups** (fewer proteins than `--min-proteins`, default 100) are left out of the charts, and the report
  names them with their counts. Their rates are noise, and one of them would set a heatmap's colour scale.
- **More than 8 groups**: the 7 largest by protein count are drawn and the rest pooled as `other`. Pooling uses
  the same exact merge rules as everything else.
- **Prevalence charts** need at least 5 samples with that tool's output in a group.

See [Charts](../reference/charts.md) for every layout rule.
