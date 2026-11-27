# eukscape run

Runs `tally`, `merge` and `report` one after another on one machine. Use it for datasets small enough to tally in
one sitting (up to a few hundred samples with `--jobs`); use a cluster array for more ({doc}`../guide/cluster`).

```bash
eukscape run samples.tsv --out results/ --jobs 8 --group-by site
```

## Usage

```{argparse}
:module: eukscape.cli
:func: build_parser
:prog: eukscape
:path: run
```

## What it does

```text
eukscape tally  SHEET --out OUT/tallies  [tally options]
eukscape merge  SHEET --tallies OUT/tallies --out OUT/merged
eukscape report OUT/merged --out OUT/report  [report options]
```

It takes the options of {doc}`tally` and {doc}`report`. If any sample fails to tally, `run` stops before merging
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
