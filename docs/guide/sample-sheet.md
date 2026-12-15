# The sample sheet

Every EukScape command starts from a sample sheet: a tab-separated file with one row per sample, listing that
sample's files and metadata. You can let `eukscape sheet` write it, or write it yourself.

## Building it with `eukscape sheet`

Give `sheet` a metadata file and the folders that hold each tool's output:

```bash
eukscape sheet metadata.tsv --out samples.tsv \
    --metaeuk metaeuk_runs/ --eggnog eggnog_runs/ --dbcan dbcan_runs/ --contigs assemblies/
```

- **The metadata file** is tab-separated with a header row. It needs a `sample_id` column; every other column is
  copied into the sheet and can be used with `--group-by` (a few names are reserved; see [the sample sheet rules](sample-sheet.md#rules)).
- **The folders** can all be the same folder. Only `--metaeuk` is required; leave out a tool you didn't run.
- **The sheet** gets absolute paths, so it works from any directory. Open it, check it, edit it if needed: every
  later command reads it as it is.

`sheet` writes nothing if anything is wrong, and prints how many files it found for each column:

```text
Wrote samples.tsv: 300 samples
  metaeuk_fasta      300 found  [search]
  eggnog             300 found  [search]
  dbcan              296 found, 4 blank (not run)  [search]
  contigs            300 found  [search]
Next: eukscape validate samples.tsv
```

`[search]` means the folder was searched, `[pattern]` that a pattern was used (below), and `[metadata]` that the
column was already in your metadata file.

### How files are matched to samples

`sheet` scans each folder once, recursively, and decides for every file which sample it belongs to and which tool
wrote it.

**Which sample.** A file belongs to sample `X` when either:

- a folder in its path is named exactly `X` (per-sample folders, at any depth):

  ```text
  runs/S1/predsResults.fas
  runs/S1/dbcan/overview.tsv
  runs/S1/metaeuk/predicted_proteins.fasta
  ```

- or its file name starts with `X` followed by `.`, `_` or `-` (flat folders):

  ```text
  runs/S1.fas
  runs/S1.emapper.annotations
  runs/S1_overview.tsv
  ```

Matching is never by bare prefix, so `S1` does not pick up `S10`'s files. When several sample IDs start a file
name (`S1` and `S1_a`, say), the longest wins. A file that could still belong to two samples, such as
`runs/S1/S10.fas`, is an error rather than a guess.

**Which tool.** The file name picks candidates, and the first lines of the file confirm them:

| column | candidate names | confirmed by |
|---|---|---|
| `metaeuk_fasta` | `.fas`, `.fasta`, `.fa`, `.faa` (optionally `.gz`) | a protein FASTA |
| `eggnog` | `*.emapper.annotations` | an eggNOG-mapper header EukScape supports |
| `dbcan` | `overview.tsv`, `overview.txt`, or a name ending in `_overview.tsv` etc. | a run_dbcan overview header |
| `contigs` | `.fasta`, `.fa`, `.fna`, `.fas`, `.fsa` (optionally `.gz`) | a nucleotide FASTA without MetaEuk headers |

So MetaEuk's `*.codon.fas` (nucleotide) is not taken as proteins, and is not taken as contigs either (its headers
are MetaEuk's). run_dbcan's copy of its own input (`uniInput.faa`) is skipped by name. eggNOG-mapper's other files
(`.emapper.hits`, `.emapper.seed_orthologs`) don't match. Candidates rejected by their content are listed as a
warning.

**What is skipped.** Hidden folders (`.git`, `.snakemake`, ...) and folders a resumable pipeline leaves behind
(names ending in `.inprogress` or containing `.failed_`). An empty file is used only if it is a sample's only
candidate, so a sample with zero predicted proteins still gets a row, and `validate` then reports it.

### When a sample has no file, or two

| situation | result |
|---|---|
| no eggNOG, dbCAN or contigs file | a blank cell: "not run" for that sample |
| no MetaEuk FASTA | an error listing the samples without one |
| two or more candidates for one column | an error naming the sample and the files |
| a file that fits two samples | an error naming the file |

### Patterns, for unusual or very large layouts

If your layout defeats the matching, or the folders are very large, tell `sheet` exactly where each sample's file
is with a pattern: a path under that tool's folder containing `{sample}`.

```bash
eukscape sheet metadata.tsv --out samples.tsv \
    --metaeuk pipeline/ --metaeuk-pattern '{sample}/05_metaeuk/proteins.fasta' \
    --eggnog pipeline/ --eggnog-pattern '{sample}/08_eggnog/{sample}.emapper.annotations'
```

A pattern replaces the scan for that column, which is also the fastest option on folders with millions of files.
The file it names is still checked by content, so a wrong pattern shows up as rejected files instead of passing
silently. A sample whose pattern points at no file gets a blank cell (or an error, for MetaEuk).

Each column takes its own pattern: `--metaeuk-pattern`, `--eggnog-pattern`, `--dbcan-pattern`, `--contigs-pattern`.

### Columns already in the metadata

If the metadata file already has a path column (`metaeuk_fasta`, `eggnog`, `dbcan`, `contigs`, `gff`,
`protein_groups`) or `input_bp`, `sheet` keeps your values and does not search for that column. Relative paths are
resolved against the metadata file's folder. This lets you mix: search for most files, give a few by hand.

## Writing it by hand

The sheet is a plain TSV with a header row:

| sample_id | metaeuk_fasta | eggnog | dbcan | contigs | site | depth_m |
|---|---|---|---|---|---|---|
| S1 | S1/predsResults.fas | S1/S1.emapper.annotations | S1/dbcan/overview.tsv | S1/contigs.fasta | coastal | 5 |
| S2 | S2/predsResults.fas | S2/S2.emapper.annotations | | S2/contigs.fasta | open_ocean | 200 |

### Columns

| column | required | content |
|---|---|---|
| `sample_id` | yes | Unique ID: letters, digits, `.`, `-`, `_`. Used in output file names. |
| `metaeuk_fasta` | yes | MetaEuk predicted proteins (`*.fas`). Gzip is fine. |
| `eggnog` | no | eggNOG-mapper `*.emapper.annotations`. |
| `dbcan` | no | run_dbcan 5 `overview.tsv`, or run_dbcan 4 `overview.txt`. |
| `input_bp` | no | Total bp of the sequence MetaEuk searched, for proteins per Mb. |
| `contigs` | no | FASTA of that sequence; its bp are counted when `input_bp` is empty. |
| `protein_groups` | no | Per-sample `protein_id → group` table (see [Grouping samples and proteins](grouping.md)). |
| `gff` | no | MetaEuk GFF. Accepted and ignored. |
| anything else | no | Sample metadata, usable with `--group-by`, except the names EukScape writes itself (below). |

### Rules

- Relative paths are read relative to the sample sheet's folder.
- Every file named must exist; `validate` and `tally` list all missing files at once.
- **A blank cell means "not available".** In the example, S2 has no dbCAN result, so it is left out of every CAZyme
  number rather than counted as having no CAZymes.
- A blank metadata value groups the sample under `(no value)` in that grouping.
- Metadata columns may not use a name EukScape writes into `samples.tsv` or uses as a grouping: `protein_group`,
  `proteins`, `proteins_per_mb`, `pct_eggnog`, `pct_cog`, `pct_ko`, `pct_cazy`, `length_min`, `length_mean`,
  `length_max`, `exons_min`, `exons_mean`, `exons_max`. Rename such a column (for example `proteins_meta`).
- A sheet saved from Excel as "Unicode text" or "UTF-8 tab-delimited" works, byte-order mark and Windows line ends
  included.
- File formats are recognised from their header lines, so name your files however you like.

## After writing the sheet

Always run [eukscape validate](../commands/validate.md) before a long run. It checks every file's format in seconds and reports
problems for all samples at once.
