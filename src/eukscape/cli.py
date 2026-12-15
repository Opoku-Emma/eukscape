"""EukScape: dataset-level summaries of MetaEuk, eggNOG-mapper and run_dbcan output across many samples.
Input problems are printed as one "error:" message without a traceback; the exit status is 1."""

import argparse
import sys
from collections import Counter
from pathlib import Path

from eukscape import __version__
from eukscape.discover import SEARCHED, build_sheet
from eukscape.errors import InputError
from eukscape.merge import run_merge
from eukscape.parsers import dbcan, eggnog, metaeuk
from eukscape.report import build_report
from eukscape.sheet import metadata_columns, read_sheet, shard
from eukscape.tally import READ_ERRORS, TallyConfig, bin_labels, run_tally


## === START: Helpers === ##
def edges(text: str) -> tuple[int, ...]:
    """Comma-separated bin edges, e.g. 100,300,1000."""
    try:
        return tuple(int(x) for x in text.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r}: expected whole numbers separated by commas") from None


def tally_config(args) -> TallyConfig:
    """TallyConfig from the parsed options, bins checked before any sample is read."""
    config = TallyConfig(length_edges=args.length_bins, exon_edges=args.exon_bins,
                         dbcan_min_tools=args.dbcan_min_tools)
    if config.dbcan_min_tools < 1:
        raise InputError(f"--dbcan-min-tools {config.dbcan_min_tools}: must be 1 or more")
    if args.jobs < 1:
        raise InputError(f"--jobs {args.jobs}: must be 1 or more")
    bin_labels(config.length_edges)
    bin_labels(config.exon_edges)
    return config


def check_group_by(samples, group_by: list[str], protein_groups: Path | None) -> None:
    """Stop before any tallying when a --group-by value cannot work, rather than after it (run)."""
    usable = metadata_columns(samples)
    for column in group_by:
        if column == "protein_group":
            if protein_groups is None and not any(s.protein_groups for s in samples):
                raise InputError("--group-by protein_group: no protein groups given (a protein_groups column in "
                                 "the sheet, or --protein-groups)")
        elif column not in usable:
            raise InputError(f"--group-by {column}: not a sample sheet column; choose from protein_group"
                             + "".join(f", {c}" for c in usable))
## === END: Helpers === ##


## === START: Commands === ##
def cmd_sheet(args) -> int:
    """Find each sample's files and write the sample sheet."""
    roots = {"metaeuk_fasta": args.metaeuk, "eggnog": args.eggnog, "dbcan": args.dbcan, "contigs": args.contigs}
    patterns = {"metaeuk_fasta": args.metaeuk_pattern, "eggnog": args.eggnog_pattern,
                "dbcan": args.dbcan_pattern, "contigs": args.contigs_pattern}
    info = build_sheet(args.metadata, roots, patterns, args.out)
    print(f"Wrote {args.out}: {info['samples']:,} samples")
    for column in SEARCHED:
        if column in info["columns"]:
            source, found, missing = info["columns"][column]
            blank = f", {missing:,} blank (not run)" if missing else ""
            print(f"  {column:<14} {found:>7,} found{blank}  [{source}]")
        else:
            print(f"  {column:<14} not searched")
    if info["rejected"]:
        print(f"{len(info['rejected'])} candidate file(s) rejected by their content, e.g.:", file=sys.stderr)
        for line in info["rejected"][:10]:
            print(f"  {line}", file=sys.stderr)
    print(f"Next: eukscape validate {args.out}")
    return 0


def cmd_validate(args) -> int:
    """Check the sheet and print the formats detected in every file's first lines."""
    samples = read_sheet(args.sheet)
    seen, problems = Counter(), []
    for s in samples:
        try:
            records = metaeuk.fasta_lengths(s.metaeuk_fasta)
            first = next(records, None)
            records.close()
        except InputError as error:
            problems.append(f"{s.sample_id}: {error}")
            continue
        except READ_ERRORS as error:
            problems.append(f"{s.sample_id}: {s.metaeuk_fasta} could not be read ({type(error).__name__}: {error})")
            continue
        if first is None:
            problems.append(f"{s.sample_id}: {s.metaeuk_fasta} has no proteins")
        elif metaeuk.exons_from_header(first[0]) is None:
            seen["MetaEuk FASTA, renamed headers (no exon counts)"] += 1
        else:
            seen["MetaEuk FASTA, MetaEuk headers"] += 1
        for name, path, detect in (("eggNOG-mapper", s.eggnog, lambda p: eggnog.detect(p)[0]),
                                   ("run_dbcan", s.dbcan, dbcan.detect)):
            if path is None:
                seen[f"{name}: not given"] += 1
                continue
            try:
                seen[f"{name} {detect(path)}"] += 1
            except InputError as error:
                problems.append(f"{s.sample_id}: {error}")
            except READ_ERRORS as error:
                problems.append(f"{s.sample_id}: {path} could not be read ({type(error).__name__}: {error})")
        if s.input_bp is None and s.contigs is None:
            seen["no input_bp or contigs (left out of the yield chart)"] += 1
    print(f"{len(samples):,} samples in {args.sheet}")
    for label, n in sorted(seen.items()):
        print(f"  {n:>7,}  {label}")
    for problem in problems:
        print(f"problem: {problem}", file=sys.stderr)
    return 1 if problems else 0


def cmd_tally(args) -> int:
    """Tally the selected samples."""
    config = tally_config(args)
    if args.protein_groups is not None and not args.protein_groups.is_file():
        raise InputError(f"--protein-groups {args.protein_groups}: file not found")
    samples = read_sheet(args.sheet)
    if args.sample:
        unknown = set(args.sample) - {s.sample_id for s in samples}
        if unknown:
            raise InputError(f"not in the sheet: {', '.join(sorted(unknown))}")
        samples = [s for s in samples if s.sample_id in set(args.sample)]
    elif args.shard:
        samples = shard(samples, args.shard)
    failed = run_tally(samples, args.out, config, args.protein_groups, args.force, args.jobs)
    if failed:
        print(f"{len(failed)} of {len(samples)} sample(s) failed: {', '.join(failed)}", file=sys.stderr)
        return 1
    return 0


def cmd_merge(args) -> int:
    """Merge the tallies."""
    info = run_merge(read_sheet(args.sheet, check_files=False), args.tallies, args.out, args.allow_missing)
    print(f"Merged {info['samples_merged']:,} of {info['samples_in_sheet']:,} samples "
          f"({info['proteins']:,} proteins) into {args.out}")
    return 0


def cmd_report(args) -> int:
    """Statistics, charts and the report."""
    paths = build_report(args.merged, args.out, args.group_by, args.top, args.min_proteins,
                         tuple(args.format.split(",")))
    print("Report: " + ", ".join(str(p) for p in paths))
    return 0


def cmd_run(args) -> int:
    """tally, merge and report in one go on this machine."""
    out = args.out
    check_group_by(read_sheet(args.sheet), args.group_by, args.protein_groups)
    args.sample, args.shard, args.force, args.out = None, None, False, out / "tallies"
    if cmd_tally(args):
        return 1
    args.tallies, args.out, args.allow_missing = out / "tallies", out / "merged", False
    cmd_merge(args)
    args.merged, args.out = out / "merged", out / "report"
    return cmd_report(args)
## === END: Commands === ##


## === START: Parser === ##
def add_tally_options(p: argparse.ArgumentParser) -> None:
    """Options shared by tally and run."""
    p.add_argument("--protein-groups", type=Path,
                   help="TSV with columns sample_id, protein_id, group, for all samples at once")
    p.add_argument("--length-bins", type=edges, default=(100, 300, 1000),
                   help="protein length bin edges in aa, comma-separated (default: 100,300,1000)")
    p.add_argument("--exon-bins", type=edges, default=(2, 4, 10),
                   help="exons-per-protein bin edges, comma-separated (default: 2,4,10)")
    p.add_argument("--dbcan-min-tools", type=int, default=2,
                   help="run_dbcan 4 only: tools that must report a family (default: %(default)s)")
    p.add_argument("--jobs", type=int, default=1, help="samples tallied in parallel (default: %(default)s)")


def add_report_options(p: argparse.ArgumentParser) -> None:
    """Options shared by report and run."""
    p.add_argument("--group-by", action="append", default=[], help="sample column or protein_group; repeatable")
    p.add_argument("--top", type=int, default=20, help="features shown per chart and table (default: %(default)s)")
    p.add_argument("--min-proteins", type=int, default=100,
                   help="smallest sample or group used for rates and drawn in charts (default: %(default)s)")
    p.add_argument("--format", default="svg,pdf",
                   help="chart formats, comma-separated, from svg, pdf, png (default: %(default)s)")


def build_parser() -> argparse.ArgumentParser:
    """The argparse tree."""
    parser = argparse.ArgumentParser(prog="eukscape", description=__doc__.splitlines()[0])
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("sheet", help="build the sample sheet by finding each sample's files")
    p.add_argument("metadata", type=Path, help="TSV with a sample_id column and any metadata columns")
    p.add_argument("--out", type=Path, required=True, help="sample sheet to write")
    for option, what in (("metaeuk", "MetaEuk protein FASTA"), ("eggnog", "eggNOG-mapper .emapper.annotations file"),
                         ("dbcan", "run_dbcan overview.tsv / overview.txt"), ("contigs", "contig FASTA")):
        p.add_argument(f"--{option}", type=Path, metavar="DIR", help=f"folder searched for each sample's {what}")
        p.add_argument(f"--{option}-pattern", metavar="TEMPLATE",
                       help=f"path under --{option} with {{sample}}, e.g. '{{sample}}/file'; skips the search")
    p.set_defaults(func=cmd_sheet)

    p = sub.add_parser("validate", help="check the sample sheet and detected file formats")
    p.add_argument("sheet", type=Path, help="sample sheet (TSV) to check")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("tally", help="reduce samples to count tables")
    p.add_argument("sheet", type=Path, help="sample sheet (TSV)")
    p.add_argument("--out", type=Path, required=True, help="folder for the per-sample tallies")
    which = p.add_mutually_exclusive_group()
    which.add_argument("--sample", action="append", help="sample_id to tally; repeatable")
    which.add_argument("--shard", help="K/N: the K-th of N contiguous blocks of rows (e.g. a Slurm array task)")
    p.add_argument("--force", action="store_true", help="re-tally samples whose tally is up to date")
    add_tally_options(p)
    p.set_defaults(func=cmd_tally)

    p = sub.add_parser("merge", help="combine tallies into matrices and a per-sample summary")
    p.add_argument("sheet", type=Path, help="sample sheet (TSV) the tallies were made from")
    p.add_argument("--tallies", type=Path, required=True, help="folder written by tally")
    p.add_argument("--out", type=Path, required=True, help="folder for the merged tables")
    p.add_argument("--allow-missing", action="store_true", help="merge even if some samples have no tally")
    p.set_defaults(func=cmd_merge)

    p = sub.add_parser("report", help="statistics, charts and report from a merge directory")
    p.add_argument("merged", type=Path, help="folder written by merge")
    p.add_argument("--out", type=Path, required=True, help="folder for the report, tables and charts")
    add_report_options(p)
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("run", help="tally, merge and report on one machine")
    p.add_argument("sheet", type=Path, help="sample sheet (TSV)")
    p.add_argument("--out", type=Path, required=True, help="folder for tallies/, merged/ and report/")
    add_tally_options(p)
    add_report_options(p)
    p.set_defaults(func=cmd_run)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run one command; input errors become a one-line message and exit status 1."""
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except InputError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
## === END: Parser === ##
