# Installation

EukScape needs Python 3.10 or later. Its only runtime dependencies are [polars](https://pola.rs) (1.30 or later) and
[matplotlib](https://matplotlib.org); both are installed automatically.

Check your Python first with `python3 --version`. If it is older than 3.10, as on many clusters, load or install a
newer one before installing EukScape (for example `module load python/3.12` on clusters that use modules, or a
conda environment as below).

## From GitHub

```bash
pip install git+https://github.com/Opoku-Emma/eukscape.git
```

or from a clone:

```bash
git clone https://github.com/Opoku-Emma/eukscape.git
cd eukscape
pip install .
```

The clone also gives you the example study in `examples/data/` (see the [Quick start](quickstart.md)); the one-line
`pip install git+...` installs the command only.

Check that it works:

```bash
eukscape --version
eukscape --help
```

## In a virtual environment

On a shared server or cluster, install into your own environment rather than the system Python:

```bash
python -m venv ~/envs/eukscape
source ~/envs/eukscape/bin/activate
pip install git+https://github.com/Opoku-Emma/eukscape.git
```

A conda or mamba environment works the same way:

```bash
mamba create -n eukscape python=3.12
mamba activate eukscape
pip install git+https://github.com/Opoku-Emma/eukscape.git
```

On a cluster, install from a login node (it only downloads packages) and run EukScape itself in jobs. See
[Running on a cluster](guide/cluster.md).

## What EukScape does not install

EukScape summarises the output of MetaEuk, eggNOG-mapper and run_dbcan; it does not run them. Install those tools
(and their databases) separately, following their own documentation. See [Preparing the inputs](guide/inputs.md) for how to run them so
that EukScape can read their output.

## For development

The repository uses [pixi](https://pixi.sh) for a reproducible development environment:

```bash
git clone https://github.com/Opoku-Emma/eukscape.git
cd eukscape
pixi install          # Python, polars, matplotlib, pytest, ruff
pixi run test         # the test suite
pixi run lint         # ruff
pixi run docs         # build this documentation into docs/_build/html
```
