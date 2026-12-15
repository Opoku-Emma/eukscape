# Example study

A study to try EukScape on: 100 samples from three habitats, with the output of MetaEuk, eggNOG-mapper and run_dbcan
for each, laid out as the tools write it.

**The data are synthetic.** Sequences, annotations and abundances are random, so the numbers mean nothing
biologically. The files follow the real formats exactly: MetaEuk headers with exon coordinates, eggNOG-mapper 2.1
annotations with their comment lines and footer, and run_dbcan 5 overviews with protein IDs cut to 80 characters.

```text
data/
├── metadata.tsv                     sample_id, habitat, depth_m, season, input_bp
└── runs/
    ├── EX001/
    │   ├── predsResults.fas.gz              MetaEuk predicted proteins
    │   ├── EX001.emapper.annotations.gz     eggNOG-mapper
    │   └── dbcan/overview.tsv               run_dbcan
    ├── ...
    └── EX090/                               no run_dbcan output (see below)
```

| habitat | samples | built in |
|---|---|---|
| `coastal` | EX001-EX034 | baseline |
| `open_ocean` | EX035-EX067 | fewer proteins per Mb and the fewest CAZymes, mostly glycosyltransferases (GT2, GT4) |
| `sediment` | EX068-EX100 | more proteins per Mb and about twice the CAZymes, rich in AA9, GH7, GH5 and CBM1 |

EX090 has no run_dbcan output, as when a tool was not run for a sample. `eukscape sheet` leaves its `dbcan` cell
blank, and it is left out of every CAZyme number rather than counted as having none.

## Run it

From the repository root (under a minute):

```bash
cd examples/data
eukscape sheet metadata.tsv --metaeuk runs --eggnog runs --dbcan runs --out samples.tsv
eukscape validate samples.tsv
eukscape run samples.tsv --out results --jobs 4 --group-by habitat --group-by season
```

Then open `results/report/report.html`. The habitat differences listed above should show up in the yield, CAZyme
class and CAZyme family charts. `samples.tsv` and `results/` are ignored by git, so you can rerun freely.

See the [Quick start](../../docs/quickstart.md) for what each step does.
