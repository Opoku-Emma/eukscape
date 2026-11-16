#!/bin/bash
# Tally a large sample sheet as a Slurm array: each task takes one contiguous block of rows; a resubmission
# skips samples whose tally is complete and current. Usage: see "Submit" below.
#SBATCH --job-name=mv_tally
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=04:00:00
#SBATCH --output=logs/tally_%A_%a.out

## === START: Submit (run these on the login node, not this script) === ##
# mkdir -p logs
# jid=$(sbatch --parsable --array=1-100%20 examples/slurm_tally.sh samples.tsv tallies/)
# sbatch --dependency=afterok:$jid --mem=16G --time=01:00:00 --output=logs/merge_%j.out \
#     --wrap "metavisualize merge samples.tsv --tallies tallies/ --out merged/"
## === END: Submit (run these on the login node, not this script) === ##

## === START: Tally one block === ##
set -euo pipefail
SHEET=${1:?sample sheet}
OUT=${2:?tally directory}
# Works for any array range (0-99 or 1-100): block K of N counted from the range's start.
K=$(( SLURM_ARRAY_TASK_ID - SLURM_ARRAY_TASK_MIN + 1 ))
N=$(( SLURM_ARRAY_TASK_MAX - SLURM_ARRAY_TASK_MIN + 1 ))
metavisualize tally "$SHEET" --out "$OUT" --shard "$K/$N"
## === END: Tally one block === ##
