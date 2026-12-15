"""Sphinx configuration for the EukScape documentation (Read the Docs theme, Markdown pages via MyST).
The command reference is generated from eukscape.cli.build_parser, so it always matches `--help`."""

import sys
from pathlib import Path

## === START: Project === ##
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from eukscape import __version__  # noqa: E402

project = "EukScape"
author = "Opoku Emma"
copyright = "2026, Opoku Emma"
release = __version__
version = ".".join(__version__.split(".")[:2])
## === END: Project === ##

## === START: Build === ##
extensions = ["myst_parser", "sphinxarg.ext", "sphinx.ext.githubpages"]
source_suffix = {".md": "markdown"}
# SPEC.md is the developer design record, not user documentation.
exclude_patterns = ["_build", "SPEC.md"]
myst_enable_extensions = ["colon_fence", "deflist", "dollarmath"]
myst_heading_anchors = 3
# Option names like --metaeuk must stay two hyphens, not become an en dash.
smartquotes = False
## === END: Build === ##

## === START: HTML === ##
html_theme = "sphinx_rtd_theme"
html_title = f"EukScape {release}"
# Where the site is published (GitHub Pages for now); gives every page its canonical URL.
html_theme_options = {"navigation_depth": 3, "collapse_navigation": False}
html_context = {"display_github": True, "github_user": "Opoku-Emma", "github_repo": "eukscape",
                "github_version": "main", "conf_py_path": "/docs/"}
## === END: HTML === ##
