"""docs: the pages read on GitHub as well as on the docs site, and their generated blocks match the program.
Sphinx-only syntax is allowed in docs/index.md alone (the site's table of contents)."""

import importlib.util
import re
import sys
from pathlib import Path

import pytest

## === START: Helpers === ##
DOCS = Path(__file__).resolve().parents[1] / "docs"
# Roles, labels, directives and definition lists that GitHub shows as raw text.
SPHINX_ONLY = re.compile(r"\{doc\}`|\{ref\}`|^\([a-z-]+\)=$|^```\{|^:::|^: ", re.M)


def embeds():
    """docs/update_embeds.py as a module."""
    spec = importlib.util.spec_from_file_location("update_embeds", DOCS / "update_embeds.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
## === END: Helpers === ##


## === START: Tests === ##
def test_pages_use_plain_markdown():
    pages = [p for p in DOCS.rglob("*.md") if p.name not in ("index.md", "SPEC.md") and "_build" not in p.parts]
    found = {str(p.relative_to(DOCS)): SPHINX_ONLY.findall(p.read_text()) for p in pages}
    assert {page: hits for page, hits in found.items() if hits} == {}


def test_relative_links_point_at_files():
    for page in DOCS.rglob("*.md"):
        if "_build" in page.parts:
            continue
        for target in re.findall(r"\]\(([^)#:\s]+?)(?:#[^)]*)?\)", page.read_text()):
            assert (page.parent / target).exists(), f"{page.relative_to(DOCS)}: broken link {target}"


# argparse's help layout changes between Python releases; the pages are written with the development Python.
@pytest.mark.skipif(sys.version_info[:2] != (3, 13), reason="help text is generated with Python 3.13")
def test_generated_blocks_are_current(capsys):
    assert embeds().main(["--check"]) == 0, capsys.readouterr().out
## === END: Tests === ##
