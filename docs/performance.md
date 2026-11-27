# Performance

Measured on 300 real samples (740,567 predicted proteins), with MetaEuk 7, eggNOG-mapper 2.1.12 and run_dbcan 5.2.9
output for every sample, on one core of a Linux compute node.

| step | time | peak memory |
|---|---|---|
| `sheet` | 1 s | |
| `validate` | 0.5 s | 110 MB |
| `tally` | about 1 min per 75 samples | 220 MB |
| `merge` | 5 s | 490 MB |
| `report` (3 groupings; SVG, PDF and PNG) | 10 s | 435 MB |

| output | size |
|---|---|
| tallies (300 parquet + JSON) | 4.4 MB |
| merged tables | 12 MB |
| report (3 groupings, 3 formats) | 36 MB |

## How it scales

- **`tally`** time grows with the total size of the input files; memory with the largest single sample, not with
  the number of samples. It parallelises perfectly (`--jobs`, or a cluster array).
- **`merge`** and **`report`** work on counts, a few thousand rows per sample, so they take seconds to minutes even
  for thousands of samples. KO matrices are the largest tables (samples × a few thousand KOs).
- **`sheet`** scans each folder once; with patterns it does no scanning at all.

For a sense of proportion: running run_dbcan on the same 300 samples took about 2 minutes per sample on 8 cores.
Annotation dominates the total time; EukScape adds minutes.
