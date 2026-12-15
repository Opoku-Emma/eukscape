# Running on a cluster

For a few dozen samples, `eukscape run --jobs N` on one machine is enough. For hundreds or thousands, run `tally` as a
job array, then `merge` and `report` once. Only `tally` reads the full input files (about a second per sample on one
core); every other step takes seconds.

## The array script

`tally --shard K/N` takes the K-th of N contiguous blocks of rows of the sheet (K from 1), so array task K of N runs
`--shard K/N`. [examples/slurm_tally.sh](../../examples/slurm_tally.sh) does this:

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

## === START: Submit (run these commands, not this script) === ##
# mkdir -p logs
# jid=$(sbatch --parsable --array=1-100%20 examples/slurm_tally.sh samples.tsv tallies/)
# sbatch --dependency=afterok:$jid --mem=16G --time=01:00:00 --output=logs/merge_%j.out \
#     --wrap "eukscape merge samples.tsv --tallies tallies/ --out merged/"
## === END: Submit (run these commands, not this script) === ##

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
eukscape sheet metadata.tsv --out samples.tsv --metaeuk runs/ --eggnog runs/ --dbcan runs/
eukscape validate samples.tsv

mkdir -p logs
jid=$(sbatch --parsable --array=1-40%10 examples/slurm_tally.sh samples.tsv tallies/)
sbatch --dependency=afterok:$jid --mem=16G --time=01:00:00 --output=logs/report_%j.out \
    --wrap "eukscape merge samples.tsv --tallies tallies/ --out merged/ && \
            eukscape report merged/ --out report/ --group-by site"
```

`tally` memory depends on the largest single sample, not
on the number of samples; 8 GB is ample for typical metagenome assemblies.

## Failures and resubmission

- Resubmit the same array after a failure: `tally` skips samples whose tally is complete and up to date.
- A sample with an input problem is printed as `[S1] FAILED: ...`. The task goes on with its other samples and exits
  non-zero, so a merge job chained with `afterok` does not start.
- `merge` lists every sample without a complete tally. Fix them and resubmit, or pass `--allow-missing` to merge the
  rest.
