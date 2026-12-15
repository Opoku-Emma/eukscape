# eukscape run

Runs `tally`, `merge` and `report` one after another on one machine. Use it for datasets small enough to tally in
one sitting (up to a few hundred samples with `--jobs`); use a cluster array for more ([Running on a cluster](../guide/cluster.md)).

```bash
eukscape run samples.tsv --out results/ --jobs 8 --group-by site
```

## Usage

<!-- usage: run (written by docs/update_embeds.py from `eukscape run --help`; do not edit by hand) -->
```text
usage: eukscape run [-h] --out OUT [--protein-groups PROTEIN_GROUPS] [--length-bins LENGTH_BINS]
                    [--exon-bins EXON_BINS] [--dbcan-min-tools DBCAN_MIN_TOOLS] [--jobs JOBS]
                    [--group-by GROUP_BY] [--top TOP] [--min-proteins MIN_PROTEINS]
                    [--format FORMAT]
                    sheet

positional arguments:
  sheet

options:
  -h, --help            show this help message and exit
  --out OUT
  --protein-groups PROTEIN_GROUPS
                        TSV sample_id, protein_id, group for all samples
  --length-bins LENGTH_BINS
                        length bin edges in aa
  --exon-bins EXON_BINS
                        exons-per-protein bin edges
  --dbcan-min-tools DBCAN_MIN_TOOLS
                        run_dbcan v4 only: tools that must agree
  --jobs JOBS           samples tallied in parallel
  --group-by GROUP_BY   sample column or protein_group; repeatable
  --top TOP             features shown per chart and table
  --min-proteins MIN_PROTEINS
                        smallest sample or group used for rates
  --format FORMAT       chart formats, comma-separated
```
<!-- /usage -->

## What it does

```text
eukscape tally  SHEET --out OUT/tallies  [tally options]
eukscape merge  SHEET --tallies OUT/tallies --out OUT/merged
eukscape report OUT/merged --out OUT/report  [report options]
```

It takes the options of [eukscape tally](tally.md) and [eukscape report](report.md). If any sample fails to tally, `run` stops before merging
and lists the failures; fix them and run it again (samples already tallied are skipped).

## Output

```text
OUT/
├── tallies/
├── merged/
└── report/
```

## Exit status

0 on success; 1 if any sample failed to tally or any step hit an input problem.
