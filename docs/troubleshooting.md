# Troubleshooting

Problems with the input are printed as `error: ...`, `problem: ...` or `FAILED: ...`. If you see a Python traceback
instead, please [report it](https://github.com/Opoku-Emma/eukscape/issues) with the command you ran.

## Sample sheet and metadata

| message | what to do |
|---|---|
| `no sample_id column`, `missing column(s)` | Add a header row with the column, and check the file is separated by tabs, not commas. |
| `sample_id ... has characters outside A-Z a-z 0-9 . _ -` | Rename the sample. |
| `duplicate sample_id` | List each sample once. |
| `column name(s) ... are used by EukScape's own output` | Rename the metadata column. |
| `not UTF-8 text` | In Excel, save as "UTF-8 tab-delimited". |
| `... not found` | Check the path. Relative paths are read from the sample sheet's folder. |

## Finding files with `eukscape sheet`

| message | what to do |
|---|---|
| `no MetaEuk protein FASTA found for N sample(s)` | Check the `--metaeuk` folder, and that folders or files are named by sample ID. Otherwise use `--metaeuk-pattern`. |
| `N sample(s) have several candidate files` | Use a pattern to choose one. |
| `N file(s) match more than one sample` | Rename the file or use a pattern. |

## Input files

| message | what to do |
|---|---|
| `empty file (0 bytes)` | Run the tool again for that sample, or leave the cell blank if it was not run. |
| `no '## N queries scanned' line at the end` | eggNOG-mapper did not finish. Run it again. |
| `no header row starting '#query'` | Use the `.emapper.annotations` file. |
| `eggNOG-mapper before 2.1.2 is not supported` | Annotate again with 2.1.2 or later. |
| `no 'Gene ID' column` | Use run_dbcan's `overview.tsv` or `overview.txt`. |
| `no proteins; rerun MetaEuk` | Run MetaEuk again, or remove the sample if it has no predictions. |
| `N protein ID(s) not in ...`, `N Gene ID(s) match no protein in ...` | The annotations were made from another FASTA, or the headers were renamed. Check the sample's files. |
| `an input could not be read` | The file is damaged. Check it with `gzip -t`, then copy or create it again. |

## Tally and merge

| message | what to do |
|---|---|
| `N sample(s) have no complete tally` | Run `tally` again for those samples, or use `--allow-missing`. |
| `tallies ... were made with different settings` | Tally all samples with the same bins and `--dbcan-min-tools`. |
| `tallies ... were made by different EukScape versions` | Run `tally` again. |
| `sample IDs collide once '_' is replaced by '-'` | Rename one of the samples, for example `S-1` when there is also an `S_1`. |

## Report

| problem | what to do |
|---|---|
| `--group-by ...: not a sample sheet column` | Check the spelling. If the column is new, run `merge` again. |
| `--group-by protein_group: the tallies have no protein groups` | Add [protein groups](guide/grouping.md#by-protein) and run `tally` and `merge` again. |
| A group is missing from the charts | It has fewer proteins than `--min-proteins`. Lower the value to include it. |
| The yield chart is missing | Add `contigs` or `input_bp` to the sample sheet. |
| The prevalence charts are missing | They need at least 5 samples in a group. |
| Exon counts are missing | The MetaEuk headers were renamed. Use the original FASTA. |
