# Running on a cluster

For large studies, run `tally` as a job array, then `merge` and `report` once. `eukscape tally --shard K/N` processes
the K-th of N blocks of samples.

## Slurm example

[examples/slurm_tally.sh](../../examples/slurm_tally.sh) is an array script for `tally`:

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

Submit it from the folder that holds `samples.tsv`, with a job for the remaining steps:

```bash
mkdir -p logs
jid=$(sbatch --parsable --array=1-40%10 slurm_tally.sh samples.tsv tallies/)
sbatch --dependency=afterok:$jid --mem=16G --time=01:00:00 --output=logs/report_%j.out \
    --wrap "eukscape merge samples.tsv --tallies tallies/ --out merged/ && \
            eukscape report merged/ --out report/ --group-by site"
```

If some samples fail, fix them and submit the same array again. Finished samples are skipped.

## Resources

Measured on 300 samples (740,567 proteins), using one core:

| step | time | peak memory |
|---|---|---|
| `tally` | 1 min per 75 samples | 220 MB |
| `merge` | 5 s | 490 MB |
| `report` (3 groupings) | 10 s | 435 MB |

The memory `tally` needs depends on the largest sample, not on the number of samples.
