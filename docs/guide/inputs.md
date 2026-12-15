# Preparing the inputs

EukScape reads these files, plain or gzipped:

| tool | file | required | used for |
|---|---|---|---|
| MetaEuk | predicted proteins (`*.fas`) | yes | protein counts, lengths and exons |
| eggNOG-mapper | `*.emapper.annotations` | no | COG categories and KEGG orthologs |
| run_dbcan | `overview.tsv` (v5) or `overview.txt` (v4) | no | CAZyme families and classes |
| assembly | contig FASTA, or its size in bp | no | proteins per Mb |

See [Supported formats](../reference/formats.md) for the tool versions.

## Running the tools

For each sample:

```bash
metaeuk easy-predict contigs.fasta reference_db S1/predsResults tmp/

emapper.py -i S1/predsResults.fas --itype proteins -o S1 --output_dir S1/

run_dbcan CAZyme_annotation --mode protein --input_raw_data S1/predsResults.fas \
    --db_dir dbcan_db/ --output_dir S1/dbcan/
```

- Annotate the MetaEuk protein FASTA without renaming its headers. EukScape matches proteins by ID and reads exon
  counts from the headers.
- Don't use eggNOG-mapper's `--no_file_comments`. EukScape uses the comment lines to detect incomplete files.

Files can be in one folder per sample or all in one folder. [The sample sheet](sample-sheet.md) describes how they are
found.

## Input size

To get proteins per Mb, give the contigs MetaEuk searched, or their total length:

- `--contigs DIR` when running [eukscape sheet](../commands/sheet.md), or
- an `input_bp` column in the metadata.

If contigs were filtered before MetaEuk, use the filtered contigs.

## run_dbcan 5 protein IDs

run_dbcan 5.2 cuts protein IDs to 80 characters, so the IDs in `overview.tsv` usually differ from the MetaEuk FASTA.
EukScape restores the full IDs automatically. Keep this in mind if you join the two files in your own scripts.
