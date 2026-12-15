# eukscape run

Runs [tally](tally.md), [merge](merge.md) and [report](report.md) in one go on one machine.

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
  sheet                 sample sheet (TSV)

options:
  -h, --help            show this help message and exit
  --out OUT             folder for tallies/, merged/ and report/
  --protein-groups PROTEIN_GROUPS
                        TSV with columns sample_id, protein_id, group, for all samples at once
  --length-bins LENGTH_BINS
                        protein length bin edges in aa, comma-separated (default: 100,300,1000)
  --exon-bins EXON_BINS
                        exons-per-protein bin edges, comma-separated (default: 2,4,10)
  --dbcan-min-tools DBCAN_MIN_TOOLS
                        run_dbcan 4 only: tools that must report a family (default: 2)
  --jobs JOBS           samples tallied in parallel (default: 1)
  --group-by GROUP_BY   sample column or protein_group; repeatable
  --top TOP             features shown per chart and table (default: 20)
  --min-proteins MIN_PROTEINS
                        smallest sample or group used for rates and drawn in charts (default: 100)
  --format FORMAT       chart formats, comma-separated, from svg, pdf, png (default: svg,pdf)
```
<!-- /usage -->

## Notes

- If a sample fails, `run` stops before merging and lists the failures. Fix them and run the same command again;
  finished samples are skipped.
- For many hundreds of samples, use a [cluster array](../guide/cluster.md) instead.

## Output

```text
results/
├── tallies/
├── merged/
└── report/
```
