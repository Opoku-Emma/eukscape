# Running on a cluster

For a few dozen samples, `eukscape run --jobs N` on one machine is enough. For hundreds or thousands, run the one
slow step, `tally`, as a job array, then `merge` and `report` once.

## Why only `tally`

| step | scales with | typical cost |
|---|---|---|
| `sheet`, `validate` | number of files (reads first lines only) | seconds |
| `tally` | total size of all inputs | about a second per sample, one core |
| `merge` | number of samples × features (small counts) | seconds |
| `report` | number of samples and groups | seconds |

`tally` reads each sample's full FASTA and annotation files and reduces them to a small count table. Samples are
independent, so they can be spread across as many jobs as you like. Everything after that works on the counts.

## Sharding the sheet

`tally --shard K/N` takes the K-th of N contiguous blocks of rows of the sheet (K from 1). With a Slurm array of N
tasks, task K runs `--shard K/N`, so the whole sheet is covered without writing any lists of samples.

[examples/slurm_tally.sh](../../examples/slurm_tally.sh) does this:

<!-- include: examples/slurm_tally.sh (written by docs/update_embeds.py; do not edit by hand) -->
```bash
#!/bin/bash
# Tally a large sample sheet as a Slurm array: each task takes one contiguous block of rows; a resubmission
# skips samples whose tally is complete and current. Usage: see "Submit" below.
#SBATCH --job-name=eukscape_tally
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=04:00:00
#SBATCH --output=logs/tally_%A_%a.out

## === START: Submit (run these on the login node, not this script) === ##
# mkdir -p logs
# jid=$(sbatch --parsable --array=1-100%20 examples/slurm_tally.sh samples.tsv tallies/)
# sbatch --dependency=afterok:$jid --mem=16G --time=01:00:00 --output=logs/merge_%j.out \
#     --wrap "eukscape merge samples.tsv --tallies tallies/ --out merged/"
## === END: Submit (run these on the login node, not this script) === ##

## === START: Tally one block === ##
set -euo pipefail
SHEET=${1:?sample sheet}
OUT=${2:?tally directory}
# Works for any array range (0-99 or 1-100): block K of N counted from the range's start.
K=$(( SLURM_ARRAY_TASK_ID - SLURM_ARRAY_TASK_MIN + 1 ))
N=$(( SLURM_ARRAY_TASK_MAX - SLURM_ARRAY_TASK_MIN + 1 ))
eukscape tally "$SHEET" --out "$OUT" --shard "$K/$N"
## === END: Tally one block === ##
```
<!-- /include -->

## A complete run

```bash
# Once, on the login node: seconds, reads only file headers.
eukscape sheet metadata.tsv --out samples.tsv --metaeuk runs/ --eggnog runs/ --dbcan runs/
eukscape validate samples.tsv

mkdir -p logs
jid=$(sbatch --parsable --array=1-40%10 examples/slurm_tally.sh samples.tsv tallies/)
sbatch --dependency=afterok:$jid --mem=16G --time=01:00:00 --output=logs/report_%j.out \
    --wrap "eukscape merge samples.tsv --tallies tallies/ --out merged/ && \
            eukscape report merged/ --out report/ --group-by site"
```

Add your site's partition (`-p`) and account (`-A`) options. If your cluster discourages running anything on login
nodes, put `sheet` and `validate` in a small job too.

## Sizing the array

- **Give each task minutes of work, not seconds.** Thousands of very short jobs strain most schedulers. At about a
  second per sample, 50 to 200 samples per task is a good range: for 4,000 samples, `--array=1-40`.
- **Throttle the array** (`%10` above) so a burst of job starts doesn't flood the scheduler.
- **Memory** is set by the largest single sample, not by the number of samples. A few GB is plenty for typical
  metagenome assemblies; 8 GB leaves a wide margin.
- **One core per task.** `tally` processes one sample at a time within a task. (`--jobs N` runs N samples in
  parallel on one machine instead; use it with `--cpus-per-task=N` if you prefer fewer, larger tasks.)

## Failures and resubmission

- Each tally is written to temporary files and renamed into place, and its JSON is renamed last. A tally with a
  JSON is complete; a task killed mid-sample leaves nothing that looks finished.
- `tally` skips samples whose tally is up to date: same input files (path, size, modification time) and same
  settings. Resubmitting the whole array after a failure redoes only the missing or changed samples.
- An input problem in one sample (a malformed file, an annotation ID not in the FASTA) is printed as
  `[S1] FAILED: ...`; the task carries on with its other samples and exits non-zero at the end, so the merge job
  (chained with `afterok`) does not start on an incomplete set.
- `merge` lists every sample without a complete tally. Fix them and resubmit, or pass `--allow-missing` to merge
  what is there.

## Other schedulers

Nothing in EukScape is Slurm-specific. With PBS/Torque use `$PBS_ARRAYID`, with SGE `$SGE_TASK_ID`, and with
Snakemake or Nextflow run one `tally --sample ID` (or one `--shard K/N`) per job.
