"""report: statistics, charts and report.md / report.html for each --group-by, from a merge directory.
markdown() writes the tables; build_report is not yet implemented."""

from pathlib import Path

import polars as pl


## === START: Markdown === ##
def markdown(frame: pl.DataFrame, floatfmt: str = ".1f") -> str:
    """GitHub table: integers with thousands separators, floats to floatfmt, text as is."""
    def cell(v):
        if v is None:
            return ""
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return str(v)
        return f"{v:,}" if isinstance(v, int) else format(v, floatfmt)
    lines = ["| " + " | ".join(frame.columns) + " |", "|" + "|".join("---" for _ in frame.columns) + "|"]
    lines += ["| " + " | ".join(cell(v) for v in row) + " |" for row in frame.iter_rows()]
    return "\n".join(lines)
## === END: Markdown === ##


## === START: Report === ##
def build_report(merged_dir: Path, out_dir: Path, group_by: list[str], top: int, min_proteins: int,
                 formats: tuple[str, ...]) -> None:
    """Write REPORT_DIR/by_<col>/ tables, charts, report.md and report.html; ported from write_report."""
    raise NotImplementedError("report is not implemented yet; tally and merge outputs are ready to use")
## === END: Report === ##
