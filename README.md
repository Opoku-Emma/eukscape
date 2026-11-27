# EukScape

Dataset-level summaries of eukaryotic gene predictions and their functional annotations, across hundreds to
thousands of samples.

EukScape reads the raw output of **MetaEuk**, **eggNOG-mapper** and **dbCAN** (run_dbcan) for every sample in
a study. It writes tables and publication-ready charts that describe the whole dataset:

- how many proteins were predicted per Mb of input sequence;
- protein length and exon structure;
- what share of proteins were annotated;
- COG category profiles, KEGG orthologs (KOs) and CAZyme classes and families.

Every summary can be split by any sample metadata you supply (site, depth, season, treatment, habitat...) or by a
protein-level grouping you supply (taxon, bin, quality class...).

It does not make per-sample reports, and it does not do taxonomy. Groups come from your own columns, so it works
with any classifier or none.

> **Status:** pre-release (0.1.0.dev). All commands work and have been tested on real MetaEuk 7, eggNOG-mapper
> 2.1.12 and run_dbcan 5.2.9 output from 300 samples. Command names and output columns may still change before
> 0.1.0.

## Contents

- [Why](#why)
- [Install](#install)
- [Quick start](#quick-start)
- [Preparing the inputs](#preparing-the-inputs)
- [The sample sheet](#the-sample-sheet)
- [Grouping proteins](#grouping-proteins)
- [Commands](#commands)
- [Running on a cluster](#running-on-a-cluster)
- [Outputs](#outputs)
- [How the numbers are computed](#how-the-numbers-are-computed)
- [Supported tool versions](#supported-tool-versions)
- [Performance](#performance)
- [Citing](#citing)

## Why

MetaEuk, eggNOG-mapper and run_dbcan each write one set of files per sample. Turning a few thousand of them into one
figure usually means a custom script that loads everything into memory. That script then has to be rewritten when
the grouping changes.

EukScape splits the job into two steps:

1. **Tally:** each sample becomes a small table of counts, a few thousand rows that hold no protein-level data. This
   step runs independently per sample, so it can be spread across a cluster.
2. **Merge and report:** the tallies are combined *exactly*: every number is a sum, minimum or maximum, never an
   average of averages. Tables and charts are then drawn from the combined counts.

Memory is bounded by the largest single sample, not by the size of the dataset.

## Install

Requires Python ≥ 3.10. The runtime dependencies are only `polars` and `matplotlib`.

From GitHub:

```bash
pip install git+https://github.com/Opoku-Emma/eukscape.git
```

or from a clone:

```bash
git clone https://github.com/Opoku-Emma/eukscape.git
cd eukscape
pip install .
```

PyPI and bioconda packages are planned for the first release.

For development, the repository uses [pixi](https://pixi.sh):

```bash
pixi install
pixi run test
pixi run lint
```

## Quick start

```bash
# metadata.tsv: a sample_id column plus any metadata (site, depth, ...)
eukscape sheet metadata.tsv --metaeuk runs/ --eggnog runs/ --dbcan runs/ --out samples.tsv
eukscape validate samples.tsv                 # check every file and the formats detected, before a long run
eukscape run samples.tsv --out results/ --jobs 8 --group-by site
```

`sheet` finds each sample's files and writes the sample sheet (see [The sample sheet](#the-sample-sheet)). `run`
does `tally`, `merge` and `report` on one machine. Open `results/report/report.html` to see every chart and table in
one page.

For large datasets, run the steps separately (see [Running on a cluster](#running-on-a-cluster)):

```bash
eukscape tally  samples.tsv --out tallies/
eukscape merge  samples.tsv --tallies tallies/ --out merged/
eukscape report merged/ --out report/ --group-by site --group-by protein_group
```

## Preparing the inputs

EukScape reads the files the three tools write by default; nothing needs converting. Two rules matter:

1. **Annotate the MetaEuk protein FASTA as it is.** eggNOG-mapper and run_dbcan must be run on the same FASTA,
   without renaming the headers, so their protein IDs match MetaEuk's. The exon count of each protein is read from
   its MetaEuk header. Proteins with renamed headers are still counted, but without exon statistics.
2. **Keep eggNOG-mapper's header row.** Don't use `--no_file_comments`.

A typical per-sample run looks like this:

```bash
# Gene prediction
metaeuk easy-predict contigs.fasta reference_db S1/predsResults tmp/

# Functional annotation of the predicted proteins
emapper.py -i S1/predsResults.fas --itype proteins -o S1 --output_dir S1/

# CAZymes
run_dbcan CAZyme_annotation --mode protein --input_raw_data S1/predsResults.fas \
    --db_dir dbcan_db/ --output_dir S1/dbcan/
```

eggNOG-mapper and dbCAN are optional; each sample can have either, both or neither. MetaEuk output is the only
required input.

> **Note on run_dbcan 5:** run_dbcan 5 shortens every protein ID to 80 characters and keeps no record of the
> original. MetaEuk headers are usually longer than that. EukScape replays run_dbcan's renaming rule over the
> sample's FASTA to recover each full ID. It stops with an error if any ID cannot be matched unambiguously. You don't
> need to do anything, but if you join run_dbcan 5 output to MetaEuk proteins in your own scripts, this affects you
> too.

## The sample sheet

The sample sheet lists every sample's files and metadata. Let `eukscape sheet` write it: give it a metadata TSV
with a `sample_id` column (plus any columns you want to group by) and the folders holding each tool's output.

```bash
eukscape sheet metadata.tsv --out samples.tsv \
    --metaeuk metaeuk_runs/ --eggnog eggnog_runs/ --dbcan dbcan_runs/ --contigs assemblies/
eukscape validate samples.tsv
```

Only `--metaeuk` is required; the folders can all be the same folder. The sheet gets absolute paths, so it works
from any directory, and you can open and edit it before running anything else. `sheet` prints how many files it
found for each tool.

How files are matched to samples:

- **Per-sample folders** (`runs/S1/predsResults.fas`, `runs/S1/dbcan/overview.tsv`,
  `runs/S1/metaeuk/predicted_proteins.fasta`): a file belongs to the sample whose ID is the exact name of a folder in
  its path.
- **Flat folders** (`runs/S1.fas`, `runs/S1.emapper.annotations`, `runs/S1_overview.tsv`): a file belongs to the
  sample whose ID starts its name, followed by `.`, `_` or `-`. `S1` never picks up `S10`'s files.
- Which tool a file is for comes from its name (`.fas`/`.fasta`/`.fa`/`.faa`, `.emapper.annotations`,
  `overview.tsv`/`overview.txt`) and is then confirmed from its first lines: MetaEuk's `*.codon.fas` and contig
  files are not taken as proteins, run_dbcan's copy of its input (`uniInput.faa`) is skipped, and `.emapper.hits`
  or `.seed_orthologs` are ignored.
- Folders ending in `.inprogress` or containing `.failed_` are skipped.
- A sample with no eggNOG, dbCAN or contigs file gets a blank cell ("not run"). A sample with no MetaEuk FASTA is an
  error.
- If a sample has two candidate files for one tool, `sheet` stops and names them. Point it at the right one with
  a pattern, a path under the tool's folder with `{sample}` in it. A pattern skips the search, which is also faster
  on very large folders:

  ```bash
  eukscape sheet metadata.tsv --out samples.tsv \
      --metaeuk runs/ --metaeuk-pattern '{sample}/metaeuk/predicted_proteins.fasta'
  ```

- A path column already in the metadata (for example `contigs` or `input_bp`) is kept as you wrote it and not
  searched.

You can also write the sheet by hand. It is a tab-separated file with a header row and one row per sample:

| sample_id | metaeuk_fasta | eggnog | dbcan | contigs | site | depth_m |
|---|---|---|---|---|---|---|
| S1 | S1/predsResults.fas | S1/S1.emapper.annotations | S1/dbcan/overview.tsv | S1/contigs.fasta | coastal | 5 |
| S2 | S2/predsResults.fas | S2/S2.emapper.annotations | | S2/contigs.fasta | open_ocean | 200 |

| column | required | content |
|---|---|---|
| `sample_id` | yes | Unique ID: letters, digits, `.`, `-`, `_`. Used in output file names. |
| `metaeuk_fasta` | yes | MetaEuk predicted proteins (`*.fas`). Gzip is fine. |
| `eggnog` | no | eggNOG-mapper `*.emapper.annotations`. |
| `dbcan` | no | run_dbcan 5 `overview.tsv`, or run_dbcan 4 `overview.txt`. |
| `input_bp` | no | Total bp of the sequence MetaEuk searched. Needed for the yield chart (proteins per Mb). |
| `contigs` | no | FASTA of that sequence. Its bp are counted when `input_bp` is empty. |
| `protein_groups` | no | Per-sample protein groups (see [Grouping proteins](#grouping-proteins)). |
| `gff` | no | MetaEuk GFF. Accepted but not used yet. |
| *anything else* | no | Sample metadata, usable with `--group-by`. |

- Relative paths are read relative to the sample sheet's folder.
- **A blank cell means "not available".** In the example, S2 has no dbCAN result, so it is left out of every CAZyme
  number rather than counted as having no CAZymes. EukScape never turns a missing input into a zero.
- File formats are detected from their header lines, never from file names. In a hand-written sheet, name your
  files however you like (`eukscape sheet` uses names to find candidates; use a `--<tool>-pattern` for unusual ones).

## Grouping proteins

Sample metadata groups whole samples. To group *proteins* instead, for example by taxonomic assignment, by
metagenomic bin or by a confidence class, give a table that maps protein IDs to groups. Either:

- add a `protein_groups` column to the sheet, pointing to one TSV per sample with header `protein_id<TAB>group`; or
- pass one TSV for the whole dataset with `tally --protein-groups groups.tsv`, with header
  `sample_id<TAB>protein_id<TAB>group`.

Then report with `--group-by protein_group`.

- Proteins missing from the table go to the group `(none)`.
- A table that names proteins not present in the sample's FASTA is an error, because it nearly always means the wrong
  file was paired with the sample.
- For thousands of samples, prefer the per-sample column: with the single file, every tally job re-reads the whole
  file.

## Commands

| command | what it does |
|---|---|
| `sheet METADATA --out SHEET --metaeuk DIR` | Finds each sample's files (also `--eggnog`, `--dbcan`, `--contigs` DIR) and writes the sample sheet. |
| `validate SHEET` | Checks the sheet (unique IDs, files exist) and prints the format detected for every file. Reads only headers, so it is fast. |
| `tally SHEET --out DIR` | Reduces each sample to `DIR/<sample_id>.parquet` plus a `.json` record of inputs and settings. Samples with an up-to-date tally are skipped, so it is safe to re-run. |
| `merge SHEET --tallies DIR --out DIR` | Combines all tallies. Stops and lists any sample without a complete tally, unless you pass `--allow-missing`. |
| `report MERGED --out DIR` | Computes statistics and draws the charts and the report. |
| `run SHEET --out DIR` | `tally`, `merge` and `report` on one machine. |

Options you are likely to use:

| option | command | default | meaning |
|---|---|---|---|
| `--jobs N` | tally, run | 1 | Samples tallied in parallel. |
| `--shard K/N` | tally | | Tally only the K-th of N blocks of sheet rows, e.g. one cluster array task. |
| `--sample ID` | tally | | Tally only this sample. Repeatable. |
| `--length-bins` | tally, run | `100,300,1000` | Protein length bin edges (aa). |
| `--exon-bins` | tally, run | `2,4,10` | Exons-per-protein bin edges. |
| `--group-by COL` | report, run | | A sheet column or `protein_group`. Repeatable; each gets its own folder. |
| `--top N` | report, run | 20 | Features shown per chart and table. |
| `--min-proteins N` | report, run | 100 | Samples or groups with fewer proteins are left out of rate statistics and charts. They stay in every table, and the report names them. |
| `--format` | report, run | `svg,pdf` | Chart formats: any of `svg`, `pdf`, `png`. |

Changing the bins means re-tallying, because `merge` refuses tallies made with different settings.

`eukscape <command> --help` lists every option.

## Running on a cluster

`tally` is the slow step, and every sample is independent. Split the sheet into N blocks with `--shard` and run one
block per array task. [examples/slurm_tally.sh](examples/slurm_tally.sh) does this for Slurm:

```bash
eukscape sheet metadata.tsv --out samples.tsv --metaeuk runs/ --eggnog runs/ --dbcan runs/   # once, seconds
mkdir -p logs
jid=$(sbatch --parsable --array=1-100%20 examples/slurm_tally.sh samples.tsv tallies/)
sbatch --dependency=afterok:$jid --mem=16G --time=01:00:00 --output=logs/merge_%j.out \
    --wrap "eukscape merge samples.tsv --tallies tallies/ --out merged/ && \
            eukscape report merged/ --out report/ --group-by site"
```

- Add your site's partition and account options.
- Give each task enough samples to run for at least a few minutes. Thousands of very short jobs strain most
  schedulers.
- Tallies are written atomically and finished samples are skipped, so a failed or pre-empted array can simply be
  resubmitted.

## Outputs

### `merge`

| file | content |
|---|---|
| `samples.tsv` | One row per sample: your metadata, proteins, input bp, proteins per Mb, % annotated by eggNOG, COG, KO and CAZy, and protein length and exon minimum, mean and maximum. |
| `matrix_<kind>.tsv` | Sample × feature counts for `cog`, `ko`, `cazy_family`, `cazy_class`, `length_bin` and `exon_bin`. |
| `ko_names.tsv` | Each KO with its most common gene name across the dataset. |
| `kegg_decoder_input.tsv` | KO presence per sample, ready for [KEGG-Decoder](https://github.com/bjtully/BioData). |
| `tally_long.parquet` | All tallies stacked; the input to `report`. |
| `merge_info.json` | Samples merged, tool versions and settings. |

### `report`

`report/dataset/` treats all samples as one group. Each `--group-by` adds a `report/by_<column>/` folder with the
same files split by that column. `report.html` holds every chart and table on one self-contained page that can be
emailed; `report.md` is the same report as Markdown. Re-running `report` into the same folder replaces the charts
and tables it wrote before, so nothing from an earlier run is left behind.

Tables (TSV), one row per group, with every group kept:

| file | content |
|---|---|
| `coverage.tsv` | Samples, proteins and % annotated by each source: pooled, and the median across samples. |
| `features_<kind>.tsv` | For each COG, KO, CAZy family and class: proteins, rate per 1,000 proteins, % of annotated proteins, prevalence (samples with it), and the spread of per-sample rates (min, quartiles, max). |
| `top_<kind>.tsv` | The top features by rate and by prevalence. |
| `length_exon_summary.tsv`, `length_bins.tsv`, `exon_bins.tsv` | Protein length and exon structure. |

Charts (one per file, in each format you asked for):

| file | shows |
|---|---|
| `coverage` | Share of proteins annotated by eggNOG, COG, KO and CAZy, per group. |
| `yield` | Proteins predicted vs input size, one point per sample (needs `input_bp` or `contigs`). |
| `length_distribution`, `exon_distribution` | Proteins in each length or exon-count bin. |
| `cog_profile` | COG categories per group. |
| `top_kos`, `cazy_families`, `cazy_classes` | Most frequent KOs and CAZymes per 1,000 proteins: bars for up to 4 groups, a heatmap beyond. |
| `heatmap_ko`, `heatmap_cazy_family` | Top features across individual samples, ordered by group. |
| `prevalence_ko`, `prevalence_cazy_family` | How many samples carry a feature vs how abundant it is where present. |

Charts adapt to the size of the study:

- With more than 8 groups, the 7 largest are drawn and the rest pooled as "other". The tables keep every group.
- Prevalence charts are drawn only for groups with at least 5 samples.
- Sample heatmaps show only samples with at least `--min-proteins` proteins: in a sample of 20 proteins, one protein
  is 50 per 1,000. Their colour scale stops at the 99th percentile so a few extreme cells don't wash out the rest
  (the colour bar names the cap). Sample names are labelled up to 60 samples, and the heatmaps are skipped above
  2,000 samples.
- Log axes space their tick labels to fit the panel, and point labels stay inside the panel without overlapping.
- COG charts leave out category S (function unknown), which would flatten the axis, and give its share in a note.

Colours come from a fixed palette checked for colour-vision deficiency, and a group keeps the same colour in every
chart.

## How the numbers are computed

- **One protein counts once per feature.** A protein with COG category `KL` counts once for K and once for L. A
  protein with three KOs counts once for each.
- **CAZy families** come from run_dbcan 5's recommended results. For run_dbcan 4, a family is kept when at least 2
  of its tools agree (`--dbcan-min-tools`). Subfamilies are folded into their family (`GH5_12` → `GH5`).
- **Rates** are per 1,000 proteins: pooled over all proteins in a group, and also as the spread of per-sample rates.
  The quartiles across samples are exact, not estimated.
- **Not run is not zero.** A sample without an eggNOG or dbCAN file is left out of the numerator *and* the
  denominator for that source.
- **No medians of per-protein values.** Protein length and exon statistics are minimum, mean and maximum, because
  those merge exactly across any number of samples. Length and exon distributions are reported as bins.

## Supported tool versions

Formats are detected from the header line; `eukscape validate` prints what it found for each file.

| tool | versions | notes |
|---|---|---|
| MetaEuk | 4–7 | Header layout unchanged across these versions. Tested on 7. |
| eggNOG-mapper | 2.1.x | Tested on 2.1.12. |
| eggNOG-mapper | 2.0.x | Read through column aliases. |
| eggNOG-mapper | 1.x | Not supported. You get a message saying so. |
| run_dbcan | 5.x (`overview.tsv`) | Tested on 5.2.9. Shortened protein IDs are restored automatically. |
| run_dbcan | 4.x (`overview.txt`) | Families taken from the tools' consensus. |

If your files are in a layout that isn't recognised, EukScape stops with a message saying what it expected.
Please open an issue with the first few lines of the file.

## Performance

Measured on 300 real samples (740,567 predicted proteins; MetaEuk, eggNOG-mapper and run_dbcan output for each):

| step | time | peak memory |
|---|---|---|
| `sheet` | 1 s | |
| `validate` | 0.5 s | 110 MB |
| `tally` | about 1 min per 75 samples, one core | 220 MB |
| `merge` | 5 s | 490 MB |
| `report` (3 groupings, SVG, PDF and PNG) | 10 s | 435 MB |

Tallies took 4.4 MB on disk and the merged tables 12 MB. Tally memory depends on the largest sample, not on how many
samples there are. Gene prediction and annotation take far longer than EukScape itself.

## Citing

If you use EukScape, please cite this repository. Please also cite the
tools whose output it summarises:

- Levy Karin E, Mirdita M, Söding J (2020). MetaEuk — sensitive, high-throughput gene discovery, and annotation for
  large-scale eukaryotic metagenomics. *Microbiome* 8:48.
- Cantalapiedra CP, Hernández-Plaza A, Letunic I, Bork P, Huerta-Cepas J (2021). eggNOG-mapper v2: functional
  annotation, orthology assignments, and domain prediction at the metagenomic scale. *Mol Biol Evol* 38:5825–5829.
- Zheng J, Ge Q, Yan Y, Zhang X, Huang L, Yin Y (2023). dbCAN3: automated carbohydrate-active enzyme and substrate
  annotation. *Nucleic Acids Res* 51:W115–W121.

## License

MIT. See [LICENSE](LICENSE).
