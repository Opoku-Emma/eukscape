# metavisualize

Dataset-level summaries of eukaryotic protein predictions and their annotations across hundreds to thousands of
samples. `metavisualize` reads raw **MetaEuk**, **eggNOG-mapper** and **dbCAN** (run_dbcan) output and writes
tables and charts across samples: proteins per Mb of input, protein length and exon structure, annotation coverage,
COG profiles, KEGG orthologs and CAZyme families. Each can be split by any sample metadata column or protein group.

It does not parse taxonomy. Group proteins by anything (taxon, a quality verdict) through a `protein_id → group` table.

> Status: pre-release. All commands work and have been tested on real MetaEuk 7, eggNOG-mapper 2.1 and run_dbcan 5
> output.

## Workflow

```
metavisualize validate samples.tsv                       # check files and detected formats
metavisualize tally samples.tsv --out tallies/           # one small count table per sample (parallel / Slurm array)
metavisualize merge samples.tsv --tallies tallies/ --out merged/
metavisualize report merged/ --out report/ --group-by basin
```

`metavisualize run samples.tsv --out results/ --jobs 8` does all four on one machine.

## Sample sheet

Tab-separated, with a header:

| sample_id | metaeuk_fasta | eggnog | dbcan | input_bp | basin |
|---|---|---|---|---|---|
| S1 | s1/predsResults.fas | s1/s1.emapper.annotations | s1/dbcan/overview.tsv | 48210334 | Atlantic |

Only `sample_id` and `metaeuk_fasta` are required. See [docs/SPEC.md](docs/SPEC.md#21-sample-sheet-tsv-header-required)
for every column and the supported tool versions.

## Install (development)

```
pixi install
pixi run test
pixi run lint
```
