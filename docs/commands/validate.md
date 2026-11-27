# eukscape validate

Checks a sample sheet before a long run: that every file exists and is in a format EukScape reads.

```bash
eukscape validate samples.tsv
```

## Usage

```{argparse}
:module: eukscape.cli
:func: build_parser
:prog: eukscape
:path: validate
```

## What it checks

- **The sheet**: required columns (`sample_id`, `metaeuk_fasta`), valid and unique sample IDs, and that every file
  named exists. All problems are listed at once, with their line numbers.
- **MetaEuk FASTA**: that it has at least one protein, and whether its headers are MetaEuk's (so exons can be
  counted) or renamed.
- **eggNOG-mapper**: which version's layout the header matches.
- **run_dbcan**: whether the file is a v5 `overview.tsv` or a v4 `overview.txt`.
- **Input size**: samples with neither `input_bp` nor `contigs`, which will be left out of the yield chart.

It reads only the first lines of each file, so it takes seconds for thousands of samples. It does not check that
annotation IDs match the FASTA; `tally` does that, since it has to read every line anyway.

## Output

A count of what was detected, then any problems:

```text
300 samples in samples.tsv
      300  MetaEuk FASTA, MetaEuk headers
        4  run_dbcan: not given
      296  run_dbcan 5
      300  eggNOG-mapper 2.1
problem: S17: runs/S17/S17.emapper.annotations: no header row (eggNOG-mapper --no_file_comments?); rerun without that option
```

## Exit status

0 when there are no problems; 1 when any `problem:` line was printed or the sheet itself is invalid.
