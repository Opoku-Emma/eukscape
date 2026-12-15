# Installation

EukScape requires Python 3.10 or later.

```bash
pip install git+https://github.com/Opoku-Emma/eukscape.git
eukscape --version
```

[polars](https://pola.rs) and [matplotlib](https://matplotlib.org) are installed automatically.

## In a separate environment

With venv:

```bash
python3 -m venv ~/envs/eukscape
source ~/envs/eukscape/bin/activate
pip install git+https://github.com/Opoku-Emma/eukscape.git
```

With conda or mamba:

```bash
mamba create -n eukscape python=3.12
mamba activate eukscape
pip install git+https://github.com/Opoku-Emma/eukscape.git
```

## From source

The repository includes the example study used in the [Quick start](quickstart.md).

```bash
git clone https://github.com/Opoku-Emma/eukscape.git
cd eukscape
pip install .
```

## Other tools

EukScape does not run MetaEuk, eggNOG-mapper or run_dbcan. Install them separately; see
[Preparing the inputs](guide/inputs.md).

## Development

Development uses [pixi](https://pixi.sh):

```bash
pixi install
pixi run test
pixi run lint
pixi run docs      # builds the website in docs/_build/html
```
