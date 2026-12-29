"""Command-line interface.

- `cloverbin run ...`: bin an assembly (`cloverbin.pipeline`); `--config` takes a YAML file or a
  preset name (`cloverbin.presets`: default, the released configuration, or taxonomy). Besides
  `bins.tsv` it writes each bin as `OUT/bins/<bin>.fa` (`cloverbin.io.write_bin_fastas`;
  with `--separator` every bin is one sample's, `<sample>_<bin>`), unless `--no-fasta`.
  Progress goes to stderr (`cloverbin.progress`: a live display on a terminal, dated lines
  elsewhere) and to `OUT/cloverbin.log`; the result goes to stdout, as a summary for people or
  with `--json` as one JSON object. A run that fails says why in a line or two, keeps the
  traceback in the log and returns 1 (130 when interrupted).
- `cloverbin contigs --out FILE SAMPLE=FASTA ...`: per-sample assemblies joined into one
  multi-split FASTA with sample-prefixed ids (`cloverbin.io.join_assemblies`).
- `cloverbin refs [--refs DIR] [--from FILE]`: download (or copy) the marker panel's HMM file,
  checked against its SHA-256 (`cloverbin.markers`).
- `cloverbin taxa --metabuli FILE --out FILE`: a taxa file for v0's taxonomy mode from
  Metabuli's classification (`cloverbin.taxonomy`).
- `cloverbin depth sample ...`: one sample's SAM (with secondary alignments) -> equivalence
  classes, its plain and per-assembly EM depth columns, statistics (`cloverbin.depth`).
- `cloverbin depth merge --out FILE SAMPLE_FILES...`: one depth table from the samples' columns;
  with `--halves`, one split depth table from `cloverbin depth sample --halves` files (E072).
"""

from __future__ import annotations

import argparse
import contextlib
import dataclasses
import json
import os
import shlex
import sys
import traceback
from pathlib import Path

from cloverbin import __version__

RUN_HELP = """\
output, in the --out folder:
  bins/*.fa      the genome bins
  bin_info.tsv   size, quality (marker-gene estimate) and origin of every bin
  bins.tsv       contig_id, bin_id
  run.json       the full record; written last, so it exists only for a finished run
  cloverbin.log  every step with its time, and the traceback if the run failed

for scripts and AI agents:
  cloverbin run ... --json      stdout is one JSON object: status, bins, quality, outputs
  Without a terminal, progress is plain dated lines on stderr (or --progress off).
  Exit code: 0 finished, 1 failed, 2 wrong options, 130 interrupted.
"""


def run(*args, **kwargs):
    """`cloverbin.pipeline.run`, imported when needed: it loads the numerical libraries."""
    from cloverbin.pipeline import run as pipeline_run

    return pipeline_run(*args, **kwargs)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cloverbin", description="Bin metagenomic contigs into genomes."
    )
    parser.add_argument("--version", action="version", version=f"cloverbin {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser(
        "run", help="bin an assembly", epilog=RUN_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )  # fmt: skip
    p_run.add_argument("--contigs", required=True, help="assembly FASTA (.gz allowed)")
    p_run.add_argument("--depth", help="depth TSV: contig_id then one column per sample")
    p_run.add_argument(
        "--config", default="default",
        help="YAML config file, or a preset: default (the released configuration) or "
        "taxonomy (the reference-assisted mode, needs --taxonomy); default: default",
    )  # fmt: skip
    p_run.add_argument(
        "--out", required=True, help="output directory (bins.tsv, bins/*.fa, run.json)"
    )
    p_run.add_argument(
        "--json", action="store_true", help="print the result as one JSON object, not as text"
    )
    p_run.add_argument(
        "--progress", choices=("auto", "live", "plain", "off"), default="auto",
        help="live display, plain lines, or nothing on stderr (default: live on a terminal, "
        "plain elsewhere)",
    )  # fmt: skip
    p_run.add_argument(
        "--no-fasta", action="store_true", help="write bins.tsv only, no FASTA files of bins"
    )
    p_run.add_argument(
        "--refs", help="folder of declared reference files (default: $CLOVERBIN_REFS)"
    )
    p_run.add_argument("--cache", help="folder for reusable stage outputs (marker tables)")
    p_run.add_argument("--threads", type=int, default=1, help="threads (default: 1)")
    p_run.add_argument(
        "--separator",
        help="multi-split input: separator between sample and contig name in the ids (e.g. C)",
    )
    p_run.add_argument(
        "--taxonomy",
        help="taxa file for the reference-assisted taxonomy mode (taxonomy_candidates, "
        "taxonomy_split)",
    )
    p_run.add_argument(
        "--features", help="features file (.npz: ids, x) for a v0 config with features: file"
    )
    p_run.add_argument(
        "--split-depth",
        help="split depth table (cloverbin depth merge --halves) for a v0 config with "
        "features: encoder",
    )
    p_run.add_argument(
        "--reads",
        help="reads table (TSV: sample, reads_1[, reads_2]) for a v0 config with reassemble on",
    )
    p_run.add_argument(
        "--reassemble", action="store_true",
        help="rebuild each bin from its own sample's reads with SPAdes (reassemble: own; needs "
        "--reads, about doubles the runtime)",
    )  # fmt: skip

    p_contigs = sub.add_parser(
        "contigs", help="join per-sample assemblies into one multi-split FASTA"
    )
    p_contigs.add_argument("--out", required=True, help="FASTA to write (.gz allowed)")
    p_contigs.add_argument(
        "--separator", default="C", help="between sample name and contig id (default: C)"
    )
    p_contigs.add_argument(
        "--min-length", type=int, default=0, help="leave out shorter contigs (default: keep all)"
    )
    p_contigs.add_argument(
        "assemblies", nargs="+", metavar="SAMPLE=FASTA",
        help="each sample's name and assembly; use the same names for depth and --reads",
    )  # fmt: skip

    p_refs = sub.add_parser("refs", help="download the marker gene reference (once)")
    p_refs.add_argument("--refs", help="folder to put it in (default: $CLOVERBIN_REFS)")
    p_refs.add_argument(
        "--from", dest="source", help="install from this file instead of downloading it"
    )

    p_taxa = sub.add_parser("taxa", help="write a taxa file from a classifier's output")
    p_taxa.add_argument(
        "--metabuli", required=True, help="Metabuli's classifications.tsv (--lineage 1)"
    )
    p_taxa.add_argument("--out", required=True, help="taxa file to write (TSV)")

    p_depth = sub.add_parser("depth", help="depth from SAM with secondary alignments")
    dsub = p_depth.add_subparsers(dest="depth_command", required=True)
    p_ds = dsub.add_parser(
        "sample", help="one sample's SAM -> classes, depth columns (plain, asm-em), statistics"
    )
    p_ds.add_argument("--sam", default="-", help="SAM file, or - for stdin (default)")
    p_ds.add_argument("--name", required=True, help="sample name (the depth columns' names)")
    p_ds.add_argument(
        "--out-prefix", required=True,
        help="writes PREFIX.classes.tsv.gz, PREFIX.depth.tsv.gz and PREFIX.json",
    )  # fmt: skip
    p_ds.add_argument(
        "--halves", action="store_true",
        help="also write PREFIX.halves.tsv.gz: each contig's two halves' depth (the encoder's)",
    )  # fmt: skip
    p_ds.add_argument(
        "--separator",
        help="multi-split reference: separator between assembly and contig name (e.g. C)",
    )
    p_ds.add_argument("--max-iterations", type=int, default=1000, help="EM cap (default 1000)")
    p_ds.add_argument(
        "--tolerance", type=float, default=1e-6, help="EM stop: moved-bases change (default 1e-6)"
    )
    p_ds.add_argument("--threads", type=int, default=1, help="EM threads (default: 1)")
    p_dm = dsub.add_parser("merge", help="merge sample depth files into one depth table")
    p_dm.add_argument("--out", required=True, help="depth table to write (TSV, .gz allowed)")
    p_dm.add_argument(
        "--halves", action="store_true",
        help="merge sample halves files (PREFIX.halves.tsv.gz) into a split depth table",
    )  # fmt: skip
    p_dm.add_argument(
        "files", nargs="+", help="sample depth files (PREFIX.depth.tsv.gz), or halves files"
    )

    args = parser.parse_args(argv)
    if args.command == "run":
        return _run(args, parser, sys.argv[1:] if argv is None else argv)
    if args.command == "contigs":
        from cloverbin.io import join_assemblies

        pairs = []
        for item in args.assemblies:
            name, sep, path = item.partition("=")
            if not sep:
                parser.error(f"contigs: {item!r} is not SAMPLE=FASTA")
            pairs.append((name, path))
        counts = join_assemblies(pairs, args.out, args.separator, args.min_length)
        print(f"{sum(counts.values())} contigs from {len(counts)} samples written to {args.out}")
    elif args.command == "refs":
        from cloverbin.markers import PANELS, download_reference, install_reference, is_installed
        from cloverbin.pipeline import Config
        from cloverbin.presets import preset_path

        panel = PANELS[Config.from_yaml(preset_path("default")).markers]
        folder = args.refs or os.environ.get("CLOVERBIN_REFS")
        if not folder:
            parser.error("refs: pass --refs DIR or set CLOVERBIN_REFS")
        if is_installed(panel, folder):
            print(f"{panel.name}: {Path(folder) / panel.filename} is in place")
            return 0
        if args.source:
            dest = install_reference(panel, args.source, folder)
        else:
            dest = download_reference(panel, folder)
        print(f"{panel.name}: installed {dest}")
    elif args.command == "taxa":
        from cloverbin.taxonomy import metabuli_taxa, write_taxa

        taxa = metabuli_taxa(args.metabuli)
        write_taxa(args.out, taxa)
        print(f"{len(taxa)} contigs with taxa written to {args.out}")
    elif args.command == "depth" and args.depth_command == "sample":
        from cloverbin.depth import run_sample

        with contextlib.ExitStack() as stack:
            stream = (
                sys.stdin.buffer if args.sam == "-" else stack.enter_context(open(args.sam, "rb"))
            )
            stats = run_sample(
                stream, args.name, args.out_prefix, args.separator,
                max_iterations=args.max_iterations, tolerance=args.tolerance,
                threads=args.threads, halves=args.halves,
            )  # fmt: skip
        placed = stats["templates"] - stats["unmapped_templates"]
        print(f"{args.name}: {placed:,} read pairs (or single reads) placed on "
              f"{stats['contigs']:,} contigs; depth in {args.out_prefix}.depth.tsv.gz")  # fmt: skip
    elif args.command == "depth" and args.depth_command == "merge":
        from cloverbin.depth import merge_halves, merge_tables

        (merge_halves if args.halves else merge_tables)(args.files, args.out)
        kind = "split depth" if args.halves else "depth"
        n = len(args.files)
        print(f"{kind} of {n} sample{'' if n == 1 else 's'} written to {args.out}")
    return 0


def _progress_mode(choice: str) -> str:
    """`auto`: live on a terminal that can draw it, plain lines anywhere else."""
    if choice != "auto":
        return choice
    able = sys.stderr.isatty() and os.environ.get("TERM", "") not in ("", "dumb")
    return "live" if able and "utf" in (sys.stderr.encoding or "").lower() else "plain"


def _run(args, parser: argparse.ArgumentParser, argv: list[str]) -> int:
    """`cloverbin run`: the run with its progress, then its result or what went wrong."""
    from cloverbin.progress import Reporter

    config_path = _config_path(args.config, parser)
    for name in ("contigs", "depth", "split_depth", "taxonomy", "features", "reads"):
        path = getattr(args, name)
        if path and not Path(path).is_file():
            parser.error(f"--{name.replace('_', '-')}: no such file: {path}")
    log = Path(args.out) / "cloverbin.log"
    command = shlex.join(["cloverbin", *argv])
    error = ""
    code = 0
    with Reporter(_progress_mode(args.progress), log) as reporter:
        reporter.line(f"CloverBin {__version__}, {args.threads} threads, output in {args.out}")
        reporter.line(f"command: {command}")
        try:
            from cloverbin.pipeline import Config

            config = Config.from_yaml(config_path)
            if args.reassemble:
                config = dataclasses.replace(config, reassemble="own")
            result = run(
                args.contigs, args.depth, config, args.out,
                refs_dir=args.refs, cache_dir=args.cache, threads=args.threads,
                separator=args.separator, taxonomy_path=args.taxonomy, features_path=args.features,
                split_depth_path=args.split_depth, reads_path=args.reads,
                fastas=not args.no_fasta, command=command,
            )  # fmt: skip
        except KeyboardInterrupt:
            code, error = 130, "interrupted"
        except Exception as exc:
            code = 1
            # str(KeyError("x")) is "'x'"
            error = str(exc.args[0] if isinstance(exc, KeyError) and exc.args else exc)
            error = error or type(exc).__name__
            if not isinstance(exc, (ValueError, KeyError, OSError)):
                error = f"{type(exc).__name__}: {error} (this looks like a bug in CloverBin)"
            trace = traceback.format_exc()
        if code:
            reporter.abort()
            reporter.line(f"FAILED: {error}")
            if code == 1:
                reporter.log_only(trace)
        else:
            reporter.line(f"complete: {result.summary['bins']} bins")
        step = reporter.failed
    if code:
        if args.json:
            print(json.dumps({"status": "failed", "step": step, "error": error, "log": str(log)}))
        where = f' in "{step}"' if step else ""
        print(f"\n ✖ CloverBin stopped{where}: {error}\n   Details: {log}", file=sys.stderr)
        return code
    if args.json:
        json.dump({"status": "complete", **result.summary, "log": str(log)}, sys.stdout, indent=1)
        sys.stdout.write("\n")
    else:
        from cloverbin.screen import print_summary

        outputs = result.summary["outputs"] | {str(log): "every step with its time"}
        print_summary(result.summary | {"outputs": outputs})
    return 0


def _config_path(value: str, parser: argparse.ArgumentParser) -> Path:
    """--config's file, or the file of the preset it names."""
    from cloverbin.presets import PRESETS, preset_path

    if Path(value).is_file():
        return Path(value)
    if value in PRESETS:
        return preset_path(value)
    parser.error(f"--config {value!r}: no such file, and not a preset ({', '.join(PRESETS)})")


if __name__ == "__main__":
    raise SystemExit(main())
