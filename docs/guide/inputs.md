# Preparing the inputs

EukScape reads the files MetaEuk, eggNOG-mapper and run_dbcan write by default. Nothing needs converting or
renaming, but the tools have to be run in a way that keeps their protein IDs consistent.

## What each tool contributes

| tool | file EukScape reads | required | what it adds |
|---|---|---|---|
| MetaEuk | predicted proteins FASTA (`*.fas`) | yes | protein counts, lengths, exons per protein, yield |
| eggNOG-mapper | `*.emapper.annotations` | no | eggNOG coverage, COG categories, KEGG orthologs (KOs) |
| run_dbcan | `overview.tsv` (v5) or `overview.txt` (v4) | no | CAZyme families and classes |
| assembly | contig FASTA, or a number of bp | no | proteins per Mb of input (the yield chart) |

Each sample can have any combination of eggNOG-mapper and run_dbcan output. A sample without one is left out of
that tool's numbers; it is never counted as having no hits (see [Not run is not zero](../reference/methods.md#not-run-is-not-zero)).

## The two rules

1. **Annotate the MetaEuk protein FASTA as it is.** Run eggNOG-mapper and run_dbcan on MetaEuk's predicted
   proteins without renaming the headers. EukScape joins the three tools' output on the protein ID, and reads each
   protein's exon count from its MetaEuk header.
2. **Keep eggNOG-mapper's comment lines** (don't use `--no_file_comments`). The column header is written either way,
   but the `## N queries scanned` line at the end is how EukScape tells a finished file from one cut off by a killed
   job. eggNOG-mapper 2.1.2 or later is needed (see [Supported input formats](../reference/formats.md)).

## A typical per-sample run

```bash
# Gene prediction
metaeuk easy-predict contigs.fasta reference_db S1/predsResults tmp/

# Functional annotation of the predicted proteins
emapper.py -i S1/predsResults.fas --itype proteins -o S1 --output_dir S1/

# CAZymes
run_dbcan CAZyme_annotation --mode protein --input_raw_data S1/predsResults.fas \
    --db_dir dbcan_db/ --output_dir S1/dbcan/
```

This gives, per sample:

```text
S1/
├── predsResults.fas             MetaEuk proteins (EukScape reads this)
├── predsResults.codon.fas       MetaEuk coding sequences (not used)
├── predsResults.gff             MetaEuk GFF (accepted, not used yet)
├── S1.emapper.annotations       eggNOG-mapper (EukScape reads this)
├── S1.emapper.hits, ...         not used
└── dbcan/
    ├── overview.tsv             run_dbcan 5 (EukScape reads this)
    └── ...                      not used
```

Any layout works, flat or nested; [The sample sheet](sample-sheet.md) explains how `eukscape sheet` finds the files.

## Protein IDs

The protein ID is the first word of a FASTA header. For MetaEuk that is the whole header:

```text
>target|contig|strand|bitscore|evalue|n_exons|low|high|exon_1|exon_2|...
```

eggNOG-mapper's `#query` column and run_dbcan's `Gene ID` column carry the same ID when they were run on that
FASTA. When EukScape tallies a sample it checks that every annotated ID exists in the FASTA. An ID that doesn't is
an error, because it almost always means an annotation file was paired with the wrong sample.

Proteins in the FASTA without an annotation are normal: they count as proteins, and as not annotated.

### Exon counts

The exon count is field 6 of the MetaEuk header, used only when the header has the expected number of fields
(8 plus one per exon). If headers were renamed, the proteins are still counted and annotated, but exon statistics
cover only the proteins that kept a MetaEuk header (`exons_counted` in the outputs), and `validate` reports
"renamed headers (no exon counts)". The GFF cannot fill the gap, so EukScape does not read it.

### run_dbcan 5 shortens protein IDs

Before searching, run_dbcan 5 rewrites every input ID: it keeps the first word, replaces `|` with `-` if the ID
contains `JGI`, cuts it to 80 characters, and appends `_1`, `_2`, ... when two cut IDs collide. It keeps no record
of the original IDs. MetaEuk headers are usually longer than 80 characters, so nearly every `Gene ID` in
`overview.tsv` is cut.

EukScape replays the same rule over the sample's FASTA, in the same order, to map each cut ID back to the full
MetaEuk ID. It stops with an error if any cut ID matches no protein, or matches more than one. The number of IDs
restored is recorded in each tally's JSON (`dbcan_ids_restored`). You don't need to do anything, but if you join
run_dbcan 5 output to MetaEuk proteins in your own scripts, you will hit the same problem.

## Input size (for proteins per Mb)

The yield chart and the `proteins_per_mb` column need the size of the sequence MetaEuk searched. Give either:

- an `input_bp` number in the sample sheet, or
- the contig FASTA (`contigs` column, or `--contigs DIR` to `eukscape sheet`); `tally` adds up its bp.

If you filtered contigs before running MetaEuk (by length, or to eukaryotic contigs), give the filtered FASTA, so
the yield is per Mb of sequence MetaEuk actually saw. Samples with neither are left out of the yield chart.

## Compressed files

The MetaEuk FASTA, the contig FASTA and the eggNOG-mapper annotations may be gzipped (names ending in `.gz`). The
run_dbcan overview must be plain text.

## Supported versions

Formats are recognised from each file's header line, never from its name. See [Supported input formats](../reference/formats.md) for the
versions supported and how each is detected.
