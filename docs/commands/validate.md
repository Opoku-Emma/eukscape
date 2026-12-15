# eukscape validate

Checks a sample sheet before a long run: that every file exists and is in a format EukScape reads.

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

## What it checks

- **The sheet**: required columns (`sample_id`, `metaeuk_fasta`), valid and unique sample IDs, and that every file
  named exists. All problems are listed at once, with their line numbers.
- **MetaEuk FASTA**: that it has at least one protein, and whether its headers are MetaEuk's (so exons can be
  counted) or renamed.
- **eggNOG-mapper**: which version's layout the header matches, and that the file ends with the
  `## N queries scanned` footer (a file without it was cut off; files written with `--no_file_comments` have no
  footer and are reported as "2.1 (no comment lines)").
- **run_dbcan**: whether the file is a v5 `overview.tsv` or a v4 `overview.txt`.
- **Empty files**: a 0-byte eggNOG-mapper or run_dbcan file is a problem (a killed job), not "no hits".
- **Input size**: samples with neither `input_bp` nor `contigs`, which will be left out of the yield chart.

It reads only the first lines of each file, and the end of each eggNOG-mapper file (all of it when gzipped, as a
gzipped file cannot be read from the end), so it takes seconds for thousands of samples. It does not check that
annotation IDs match the FASTA, or that a gzipped FASTA decompresses to the end; `tally` does both, since it has to
read every line anyway.

## Output

A count of what was detected, then any problems:

```text
300 samples in samples.tsv
      300  MetaEuk FASTA, MetaEuk headers
      300  eggNOG-mapper 2.1
      296  run_dbcan 5
        4  run_dbcan: not given
problem: S17: /data/study/runs/S17/S17.emapper.annotations: no '## N queries scanned' line at the end, so the file is incomplete (a killed or still-running eggNOG-mapper job); rerun it
```

## Exit status

0 when there are no problems; 1 when any `problem:` line was printed or the sheet itself is invalid.
