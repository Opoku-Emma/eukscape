# Troubleshooting

EukScape reports input problems as one `error:` (or `problem:`) message without a traceback. This page lists the
common ones, what causes them and how to fix them. A Python traceback means a bug: please
[open an issue](https://github.com/Opoku-Emma/eukscape/issues) with the command and the traceback.

## The sample sheet

`missing column(s) sample_id, metaeuk_fasta`
: The sheet has no header row, or is comma- rather than tab-separated. Every sheet needs a tab-separated header
  with at least these two columns.

`sample_id '...' is empty or has characters outside A-Z a-z 0-9 . _ -`
: Sample IDs become file names, so spaces, slashes and other characters are not allowed. Rename the sample.

`duplicate sample_id S1`
: Each sample must appear once.

`... not found` for a file
: Paths are relative to the sample sheet's folder unless absolute. `eukscape sheet` writes absolute paths.

## Matching files (`eukscape sheet`)

`no MetaEuk protein FASTA found for N sample(s)`
: No candidate file was tied to those samples, or every candidate was rejected by its content (the reason is
  listed). Check that `--metaeuk` points at the right folder and that files are filed under the sample IDs (a folder
  named exactly the ID, or a name starting with the ID followed by `.`, `_` or `-`). Otherwise give
  `--metaeuk-pattern`.

`N sample(s) have several candidate files`
: For example two protein FASTAs in one sample's folder. Name the right one with `--<tool>-pattern`.

`N file(s) match more than one sample`
: A path like `S1/S10.fas` fits both S1 (folder) and S10 (file name). Rename it or use a pattern.

## eggNOG-mapper files

`no header row (eggNOG-mapper --no_file_comments?)`
: eggNOG-mapper was run with `--no_file_comments`, which drops the header EukScape needs. Re-run without it, or
  (if you know the version) add the header line back.

`eggNOG-mapper 1.x layout is not supported`
: Re-annotate with eggNOG-mapper 2.1 or later.

`N protein ID(s) not in <fasta>`
: The annotation file has proteins the FASTA doesn't: it was made from a different FASTA, the headers were renamed
  before annotation, or the file belongs to another sample.

## run_dbcan files

`N Gene ID(s) match no protein in <fasta>`
: Even after restoring IDs that run_dbcan 5 shortened, some IDs don't match. Usually the overview belongs to another
  sample, or run_dbcan was run on a different (filtered or renamed) FASTA.

`no 'Gene ID' column; is this a run_dbcan overview file?`
: The file is not `overview.tsv`/`overview.txt`. Point the `dbcan` column at the overview file, not the folder or
  another output.

## Tally and merge

`[S1] FAILED: ...` during `tally`
: That sample's error is printed and the others carry on; the command exits 1 at the end. Fix the file and re-run
  `tally`: finished samples are skipped.

`N sample(s) have no complete tally`
: `merge` found samples in the sheet without a finished tally (a failed sample, or a cluster task that did not run).
  Re-run `tally` for them, or pass `--allow-missing` to merge the rest.

`tallies ... were made with different settings`
: Some tallies used different `--length-bins`, `--exon-bins` or `--dbcan-min-tools`. Re-tally with one setting
  (`--force`).

## Report

`--group-by X: not a sample sheet column`
: Check the spelling. A column added to the sheet after merging needs `merge` re-run first.

`--group-by protein_group: the tallies have no protein groups`
: Protein groups are counted at tally time. Add a `protein_groups` column (or `--protein-groups`) and re-tally.

A chart is missing
: Charts are skipped when they would mislead: prevalence charts need at least 5 samples in a group, sample-level
  charts are not drawn for protein groups, sample heatmaps are skipped above 2,000 samples, and the yield chart
  needs `input_bp` or `contigs`. The report notes skipped prevalence charts and groups left out of charts.

A group is missing from a chart
: Groups with fewer proteins than `--min-proteins` (default 100) are left out of charts and named in the report; the
  tables keep them. Lower `--min-proteins` to draw them.

## Exon statistics are empty

The MetaEuk headers were renamed before EukScape saw them, so exons per protein cannot be read. `validate` reports
this as "renamed headers (no exon counts)". Use the original MetaEuk FASTA.
