# The sample sheet

The sample sheet is a tab-separated file with one row per sample, listing its input files and metadata. Build it with
`eukscape sheet` or write it by hand.

## Columns

| column | required | content |
|---|---|---|
| `sample_id` | yes | unique ID: letters, digits, `.`, `-`, `_` |
| `metaeuk_fasta` | yes | MetaEuk predicted proteins |
| `eggnog` | no | eggNOG-mapper `*.emapper.annotations` |
| `dbcan` | no | run_dbcan `overview.tsv` or `overview.txt` |
| `contigs` | no | FASTA of the contigs MetaEuk searched |
| `input_bp` | no | total length of those contigs; used instead of `contigs` |
| `protein_groups` | no | table of protein groups (see [Grouping](grouping.md#by-protein)) |
| `gff` | no | accepted but not used |
| any other | no | metadata, for `--group-by` |

Example:

| sample_id | metaeuk_fasta | eggnog | dbcan | site | depth_m |
|---|---|---|---|---|---|
| S1 | S1/predsResults.fas | S1/S1.emapper.annotations | S1/dbcan/overview.tsv | coastal | 5 |
| S2 | S2/predsResults.fas | S2/S2.emapper.annotations | | open_ocean | 200 |

- Relative paths are read from the sample sheet's folder.
- Leave a cell blank when a tool was not run. The sample is then left out of that tool's results, not counted as zero.
- These names are reserved and can't be used for metadata: `protein_group`, `proteins`, `proteins_per_mb`,
  `pct_eggnog`, `pct_cog`, `pct_ko`, `pct_cazy`, `length_min`, `length_mean`, `length_max`, `exons_min`, `exons_mean`,
  `exons_max`.

## Building it with `eukscape sheet`

Write a metadata file with a `sample_id` column and any other columns:

```text
sample_id	site	depth_m	season
S1	coastal	5	summer
S2	open_ocean	200	winter
```

Then give the folders that hold each tool's output:

```bash
eukscape sheet metadata.tsv --out samples.tsv \
    --metaeuk metaeuk_runs/ --eggnog eggnog_runs/ --dbcan dbcan_runs/ --contigs assemblies/
```

Folders are searched recursively. A file belongs to sample `S1` if it is inside a folder named `S1`, or if its name
starts with `S1.`, `S1_` or `S1-`:

```text
runs/S1/predsResults.fas          runs/S1.fas
runs/S1/dbcan/overview.tsv        runs/S1_overview.tsv
```

File names are matched by type, and the contents are checked:

| column | file names |
|---|---|
| `metaeuk_fasta` | `.fas`, `.fasta`, `.fa`, `.faa` |
| `eggnog` | `.emapper.annotations` |
| `dbcan` | `overview.tsv`, `overview.txt`, or ending in `_overview.tsv`, `_overview.txt` |
| `contigs` | `.fasta`, `.fa`, `.fna`, `.fas`, `.fsa` |

A missing MetaEuk FASTA, or more than one match for the same column, is an error. Other missing files leave a blank cell.

### Patterns

If files can't be matched this way, or the folders are very large, give the path of each file with `{sample}` in place
of the sample ID:

```bash
eukscape sheet metadata.tsv --out samples.tsv \
    --metaeuk pipeline/ --metaeuk-pattern '{sample}/05_metaeuk/proteins.fasta' \
    --eggnog pipeline/ --eggnog-pattern '{sample}/08_eggnog/{sample}.emapper.annotations'
```

### Paths in the metadata

Path columns and `input_bp` already in the metadata file are kept, and no search is done for them. Relative paths there
are read from the metadata file's folder.
