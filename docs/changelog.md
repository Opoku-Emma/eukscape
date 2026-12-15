# Changelog

## 0.1.0 (unreleased)

First release.

- Commands: `sheet`, `validate`, `tally`, `merge`, `report`, `run`.
- Inputs: MetaEuk 4–7 predicted proteins; eggNOG-mapper 2.1.2 and later annotations; run_dbcan 4 and 5 overviews,
  plain or gzipped.
- Empty and cut-off files (a killed job) are errors, never "no hits"; a damaged file fails only its own sample.
- run_dbcan 5's shortened protein IDs are restored automatically.
- `sheet` finds each sample's files from a metadata table and the tools' output folders.
- Exact merging of per-sample tallies; grouping by any sample column or by a protein → group table.
- Tables and charts for annotation coverage, yield, protein length and exons, COG profiles, KEGG orthologs and
  CAZymes; a self-contained HTML report.
- KEGG-Decoder export.
- A synthetic example study in `examples/data/` (100 samples, three habitats) to try every command on.
