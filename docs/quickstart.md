# Quick start

This page runs EukScape on the example study in the repository: 100 synthetic samples from three habitats, with
MetaEuk, eggNOG-mapper and run_dbcan output. It takes less than a minute.

## 1. Get the example

```bash
git clone https://github.com/Opoku-Emma/eukscape.git
cd eukscape
pip install .
cd examples/data
```

`metadata.tsv` describes the samples, and `runs/` holds one folder of tool output per sample:

```text
sample_id	habitat	depth_m	season	input_bp
EX001	coastal	23	spring	294848
EX002	coastal	21	autumn	550978
EX003	coastal	20	spring	218544
```

## 2. Build the sample sheet

```bash
eukscape sheet metadata.tsv --metaeuk runs --eggnog runs --dbcan runs --out samples.tsv
```

```text
Wrote samples.tsv: 100 samples
  metaeuk_fasta      100 found  [search]
  eggnog             100 found  [search]
  dbcan               99 found, 1 blank (not run)  [search]
  contigs        not searched
Next: eukscape validate samples.tsv
```

## 3. Check the files

```bash
eukscape validate samples.tsv
```

```text
100 samples in samples.tsv
      100  MetaEuk FASTA, MetaEuk headers
      100  eggNOG-mapper 2.1
       99  run_dbcan 5
        1  run_dbcan: not given
```

## 4. Run the analysis

```bash
eukscape run samples.tsv --out results --jobs 4 --group-by habitat
```

```text
...
Merged 100 of 100 samples (20,328 proteins) into results/merged
Report: results/report/report.md, results/report/report.html
```

## 5. View the results

Open `results/report/report.html` in a browser. Each chart is also saved as SVG and PDF, with its data in TSV files:

```text
results/
├── tallies/             counts for each sample
├── merged/              per-sample summary and sample × feature matrices
└── report/
    ├── report.html
    ├── report.md
    ├── dataset/         charts and tables for all samples together
    └── by_habitat/      charts and tables by habitat
```

![Proteins predicted against input sequence, by habitat](images/yield.png)

## 6. Try another grouping

```bash
eukscape report results/merged --out results/report --group-by season
```

## Next steps

- [Prepare your own inputs](guide/inputs.md) and [build a sample sheet](guide/sample-sheet.md)
- [Group by metadata or by protein](guide/grouping.md)
- [Run large studies on a cluster](guide/cluster.md)
