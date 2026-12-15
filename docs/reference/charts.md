# Charts

`report` draws each chart once per grouping folder (`dataset/`, `by_<column>/`), in each `--format`. One chart per
file, sized for a journal page, with fonts embedded in PDF and text kept as text in SVG.

## The charts

| file | shows | drawn for |
|---|---|---|
| `coverage` | % of proteins with an eggNOG row, a COG category, a KO and a CAZy family, per group | all groupings |
| `yield` | proteins against input size (Mb), one dot per sample, log–log, with the median yield as a line | sample groupings; needs `input_bp` or `contigs` |
| `length_distribution` | share of proteins in each length bin, one 100 % bar per group | all |
| `exon_distribution` | share of proteins in each exons-per-protein bin | all |
| `cog_profile` | each COG category as % of COG-assigned proteins, per group | with eggNOG output |
| `top_kos` | the top `--top` KOs per 1,000 proteins | with eggNOG output |
| `cazy_classes` | CAZy classes (GH, GT, PL, CE, AA, CBM, other) per 1,000 proteins | with dbCAN output |
| `cazy_families` | the top `--top` CAZy families per 1,000 proteins | with dbCAN output |
| `heatmap_ko`, `heatmap_cazy_family` | top features (rows) across individual samples (columns), ordered by group, with a group colour strip | sample groupings, up to 2,000 samples |
| `prevalence_ko`, `prevalence_cazy_family` | each feature's prevalence (% of samples) against its pooled rate (log), one panel per group, the top 5 named | groups with ≥ 5 samples |

## How charts adapt to the data

Charts choose their form from the number of groups and samples, so the same command gives readable charts for 3
samples or 3,000.

**Groups**

- 1 group: plain bars. 2 to 4 groups: grouped bars. 5 or more: a heatmap of features × groups.
- Scatter plots colour at most 3 groups. With more, they become one panel per group, with the other samples shown
  in grey behind.
- More than 8 groups: the 7 largest by protein count are drawn and the rest pooled as `other` (pooled exactly).
- Groups with fewer than `--min-proteins` proteins are left out of the charts, and the report names them.
- When one sample holds 25 % or more of a group's proteins, the report names the group: its pooled rates mostly
  describe that sample (see [How the numbers are computed](methods.md)).

**Samples**

- Sample heatmaps show only samples with at least `--min-proteins` proteins, ordered by group and then by protein
  count. Sample names are shown up to 60 samples; above 2,000 samples the heatmaps are skipped (the group charts
  carry the information).
- A sample heatmap's colour scale stops at the 99th percentile of the nonzero cells, so a few extreme cells don't
  wash out the rest. The colour bar then ends in an arrow and its label names the cap.
- Prevalence charts are drawn only for groups with at least 5 samples with that tool's output: with one or two
  samples, every feature sits at 50 or 100 %.
- Above 1,500 points in a panel (KO prevalence on a large study), dots are drawn small, translucent and without
  outlines, so the densest region looks densest, and that layer is rasterised at 200 dpi inside the SVG and PDF so
  the files stay small.

**Axes and labels**

- Log axes use plain numbers (3,000, not 3 × 10³) and space their ticks to fit the panel: 1, 2, 3, 5 per decade over
  a short range, fewer over many decades.
- In small multiples, a panel with no panel beneath it keeps its own x-axis numbers and label.
- A figure is widened when its title would not fit (a one-panel chart with a long title).
- Point labels on prevalence charts are placed beside their point, on whichever side stays inside the panel, and
  skipped where they would overlap another label.
- COG charts leave out category S (function unknown), which is often a quarter or more of all COG assignments and
  would flatten the axis; its share in every group is given in a note.
- Long feature names are shortened with an ellipsis.

## Colours

- **Groups** use a fixed 8-colour categorical palette, in an order checked for colour-vision deficiency, and a group
  keeps its colour in every chart of a grouping.
- **Heatmaps** use one blue sequential scale; **ordered bins** a blue ramp from light to dark.
- **Leftover groups** (`other`, `(no value)`, `(none)`) are grey.

## Using the charts

- SVG for the web and for editing in Inkscape or Illustrator (text stays editable).
- PDF for manuscripts (fonts embedded as TrueType).
- PNG for slides and quick looks (`--format svg,pdf,png`).

Every chart has its numbers in a TSV in the same folder (`features_ko.tsv` behind `top_kos`, and so on), so you can
redraw any of them your own way.
