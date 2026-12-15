"""Write the generated parts of the docs pages: each command's `--help` text and the example Slurm script.
Plain Markdown blocks, so the pages read the same on GitHub as on the docs site; `--check` fails if any is stale."""

import argparse
import contextlib
import io
import os
import re
import sys
from pathlib import Path

## === START: Settings === ##
DOCS = Path(__file__).resolve().parent
ROOT = DOCS.parent
# argparse wraps help to the terminal width; a fixed width keeps the pages identical wherever they are written.
WIDTH = "100"
USAGE = re.compile(r"(<!-- usage: (\w+) [^\n]*-->\n).*?(<!-- /usage -->)", re.S)
INCLUDE = re.compile(r"(<!-- include: (\S+) [^\n]*-->\n).*?(<!-- /include -->)", re.S)
## === END: Settings === ##


## === START: Generated text === ##
def help_text(command: str) -> str:
    """`eukscape <command> --help` as printed at WIDTH columns."""
    os.environ["COLUMNS"] = WIDTH
    from eukscape.cli import build_parser

    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.suppress(SystemExit):
        build_parser().parse_args([command, "--help"])
    return out.getvalue().rstrip() + "\n"


def render(text: str) -> str:
    """The page with every usage and include block filled in."""
    text = USAGE.sub(lambda m: f"{m[1]}```text\n{help_text(m[2])}```\n{m[3]}", text)
    return INCLUDE.sub(lambda m: f"{m[1]}```bash\n{(ROOT / m[2]).read_text().rstrip()}\n```\n{m[3]}", text)
## === END: Generated text === ##


## === START: Command line === ##
def main(argv: list[str] | None = None) -> int:
    """Rewrite stale pages, or with --check list them and exit 1."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="only report pages that are out of date")
    args = parser.parse_args(argv)
    stale = []
    for page in sorted(DOCS.rglob("*.md")):
        text = page.read_text()
        new = render(text)
        if new != text:
            stale.append(page.relative_to(ROOT))
            if not args.check:
                page.write_text(new)
    for page in stale:
        print(f"{'out of date' if args.check else 'updated'}: {page}")
    return 1 if args.check and stale else 0


if __name__ == "__main__":
    sys.exit(main())
## === END: Command line === ##
