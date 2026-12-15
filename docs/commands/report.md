# eukscape report

Computes the statistics and draws the charts, for the whole dataset and for each grouping.

```bash
eukscape report merged/ --out report/ --group-by site --group-by season
```

## Usage

<!-- usage: report (written by docs/update_embeds.py from `eukscape report --help`; do not edit by hand) -->
```text
usage: eukscape report [-h] --out OUT [--group-by GROUP_BY] [--top TOP]
                       [--min-proteins MIN_PROTEINS] [--format FORMAT]
                       merged

positional arguments:
  merged                folder written by merge

options:
  -h, --help            show this help message and exit
  --out OUT             folder for the report, tables and charts
  --group-by GROUP_BY   sample column or protein_group; repeatable
  --top TOP             features shown per chart and table (default: 20)
  --min-proteins MIN_PROTEINS
                        smallest sample or group used for rates and drawn in charts (default: 100)
  --format FORMAT       chart formats, comma-separated, from svg, pdf, png (default: svg,pdf)
```
<!-- /usage -->

## Notes

- `--group-by` takes a metadata column of the sample sheet or `protein_group`. See
  [Grouping samples and proteins](../guide/grouping.md).
- Groups below `--min-proteins` are left out of the charts but kept in the tables.
- Keep `svg` in `--format`: the report page embeds the SVG charts.
- `.tsv`, `.svg`, `.pdf` and `.png` files already in a `dataset/` or `by_<column>/` folder are deleted before it is
  written again. Save edited charts elsewhere.

## Output

```text
report/
├── report.html          all charts and tables on one self-contained page
├── report.md            the same report in Markdown
├── dataset/             tables and charts for all samples together
└── by_<column>/         tables and charts for each grouping
```

See [Output files](../reference/outputs.md#report-tables) for the tables and [Charts](../reference/charts.md) for the
charts.
