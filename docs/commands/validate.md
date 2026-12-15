# eukscape validate

Checks that every file in a sample sheet exists and is in a supported format.

```bash
eukscape validate samples.tsv
```

## Usage

<!-- usage: validate (written by docs/update_embeds.py from `eukscape validate --help`; do not edit by hand) -->
```text
usage: eukscape validate [-h] sheet

positional arguments:
  sheet       sample sheet (TSV) to check

options:
  -h, --help  show this help message and exit
```
<!-- /usage -->

## Notes

- Takes seconds, even for thousands of samples: it reads only the start of each file, and the end of eggNOG-mapper
  files.
- It does not check that protein IDs match between files; [tally](tally.md) does.

## Output

The formats detected, then any problems:

```text
300 samples in samples.tsv
      300  MetaEuk FASTA, MetaEuk headers
      300  eggNOG-mapper 2.1
      296  run_dbcan 5
        4  run_dbcan: not given
problem: S17: runs/S17/S17.emapper.annotations: no '## N queries scanned' line at the end, so the file is incomplete ...
```

The exit status is 1 if there are any problems. See [Troubleshooting](../troubleshooting.md) for fixes.
