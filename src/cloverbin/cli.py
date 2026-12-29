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
- `cloverbin map --contigs FASTA --out DIR SAMPLE=R1,R2 ...`: every sample's reads mapped to all
  contigs with strobealign, and their depth tables (`cloverbin.mapping`). Progress, `--json`,
  the log and exit codes are as for `run`.
- `cloverbin show DIR`: the summary of a finished run or mapping again, with its bins one by one;
  for one that is not finished, the end of its log (and exit code 1).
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

MAIN_HELP = """\
from assemblies and reads to genomes:
  cloverbin refs                                          the marker genes, once
  cloverbin contigs --out contigs.fna S1=S1.fa S2=S2.fa   join the samples' assemblies
  cloverbin map --contigs contigs.fna --separator C --out mapped \\
      S1=S1_R1.fq.gz,S1_R2.fq.gz S2=S2_R1.fq.gz,S2_R2.fq.gz
  cloverbin run --contigs contigs.fna --depth mapped/depth.tsv.gz \\
      --split-depth mapped/halves.tsv.gz --separator C --out bins-out
Each command prints the next one. Give map and run your number of CPU threads with --threads.
"""

MAP_HELP = """\
output, in the --out folder:
  depth.tsv.gz    depth of every contig in every sample: cloverbin run --depth
  halves.tsv.gz   the same for each contig's halves: cloverbin run --split-depth
  reads.tsv       the reads table: cloverbin run --reassemble --reads
  samples/        each sample's own files
  map.json        the full record; written last, so it exists only when all is done
  cloverbin.log   every step with its time, and strobealign's messages

Repeat the command after an interruption: samples that are finished are kept.
For scripts and AI agents, --json, --progress and the exit codes work as in cloverbin run.
"""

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
        prog="cloverbin", description="Bin metagenomic contigs into genomes.", epilog=MAIN_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )  # fmt: skip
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
    _add_reporting(p_run)
    p_run.add_argument(
        "--no-fasta", action="store_true", help="write bins.tsv only, no FASTA files of bins"
    )
    p_run.add_argument(
        "--refs",
        help="folder of the marker reference (default: $CLOVERBIN_REFS, else ~/cloverbin-refs)",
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

    p_map = sub.add_parser(
        "map", help="map every sample's reads to the contigs and compute depth", epilog=MAP_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )  # fmt: skip
    p_map.add_argument("--contigs", required=True, help="FASTA from cloverbin contigs")
    p_map.add_argument("--out", required=True, help="output folder")
    p_map.add_argument(
        "--separator", help="between sample and contig name in the ids (C from cloverbin contigs)"
    )
    p_map.add_argument(
        "--reads", help="reads table instead of SAMPLE=READS (TSV: sample, reads_1[, reads_2])"
    )
    p_map.add_argument("--threads", type=int, default=1, help="threads (default: 1)")
    p_map.add_argument(
        "-r", "--read-length", type=int, help="mean read length (default: measured from the reads)"
    )
    _add_reporting(p_map)
    p_map.add_argument(
        "samples", nargs="*", metavar="SAMPLE=READS_1,READS_2",
        help="each sample's name and read files (.gz allowed); one file: interleaved or single",
    )  # fmt: skip

    p_show = sub.add_parser("show", help="show a finished run or mapping again, with its bins")
    p_show.add_argument("folder", help="the --out folder of cloverbin run or cloverbin map")
    p_show.add_argument("--json", action="store_true", help="print it as one JSON object")

    p_refs = sub.add_parser("refs", help="download the marker gene reference (once)")
    p_refs.add_argument(
        "--refs", help="folder to put it in (default: $CLOVERBIN_REFS, else ~/cloverbin-refs)"
    )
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
    given = sys.argv[1:] if argv is None else argv
    if getattr(args, "threads", 1) < 1:
        parser.error("--threads must be at least 1")
    if args.command == "run":
        return _run(args, parser, given)
    if args.command == "map":
        return _map(args, parser, given)
    if args.command == "show":
        return _show(Path(args.folder), args.json, parser)
    if args.command == "contigs":
        from cloverbin import progress
        from cloverbin.io import join_assemblies

        pairs = []
        for item in args.assemblies:
            name, sep, path = item.partition("=")
            if not sep:
                parser.error(f"contigs: {item!r} is not SAMPLE=FASTA")
            pairs.append((name, path))

        def join() -> str:
            counts = join_assemblies(pairs, args.out, args.separator, args.min_length)
            for name, n in counts.items():
                if not n:
                    progress.warn(f"{name}: no contigs in its file")
            return (f"{progress.count(sum(counts.values()), 'contig')} from "
                    f"{progress.count(len(counts), 'sample')} written to {args.out}")  # fmt: skip

        reads = " ".join(f"{name}=READS_1,READS_2" for name, _ in pairs[:3])
        return _brief("join", join, ("map each sample's reads to all contigs", (
            f"cloverbin map --contigs {shlex.quote(args.out)} --separator {args.separator} "
            f"--threads {_cpus()} --out mapped {reads}" + (" ..." if len(pairs) > 3 else ""))))
    if args.command == "refs":
        from cloverbin.markers import (
            PANELS,
            download_reference,
            install_reference,
            is_installed,
            refs_folder,
        )
        from cloverbin.pipeline import Config
        from cloverbin.presets import preset_path

        panel = PANELS[Config.from_yaml(preset_path("default")).markers]
        folder = refs_folder(args.refs)

        def fetch() -> str:
            if is_installed(panel, folder):
                return f"{panel.name}: {folder / panel.filename} is in place"
            if args.source:
                return f"{panel.name}: installed {install_reference(panel, args.source, folder)}"
            return f"{panel.name}: installed {download_reference(panel, folder)}"

        return _brief("download", fetch)
    if args.command == "taxa":
        from cloverbin.taxonomy import metabuli_taxa, write_taxa

        taxa = metabuli_taxa(args.metabuli)
        write_taxa(args.out, taxa)
        _say(f"{len(taxa):,} contigs with taxa written to {args.out}")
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
        _say(f"{args.name}: {placed:,} read pairs (or single reads) placed on "
             f"{stats['contigs']:,} contigs; depth in {args.out_prefix}.depth.tsv.gz")  # fmt: skip
    elif args.command == "depth" and args.depth_command == "merge":
        from cloverbin.depth import merge_halves, merge_tables

        def merge() -> str:
            (merge_halves if args.halves else merge_tables)(args.files, args.out)
            kind, n = "split depth" if args.halves else "depth", len(args.files)
            return f"{kind} of {n} sample{'' if n == 1 else 's'} written to {args.out}"

        return _brief("merge", merge)
    return 0


def _add_reporting(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--json", action="store_true", help="print the result as one JSON object, not as text"
    )
    parser.add_argument(
        "--progress", choices=("auto", "live", "plain", "off"), default="auto",
        help="live display, plain lines, or nothing on stderr (default: live on a terminal, "
        "plain elsewhere)",
    )  # fmt: skip


def _progress_mode(choice: str) -> str:
    """`auto`: live on a terminal that can draw it, plain lines anywhere else."""
    if choice != "auto":
        return choice
    able = sys.stderr.isatty() and os.environ.get("TERM", "") not in ("", "dumb")
    return "live" if able and "utf" in (sys.stderr.encoding or "").lower() else "plain"


def _cpus() -> int:
    """The CPU threads this process may use (a job scheduler may allow fewer than there are)."""
    if hasattr(os, "sched_getaffinity"):
        return len(os.sched_getaffinity(0))
    return os.cpu_count() or 1


def _say(text: str, seconds: float | None = None) -> None:
    from cloverbin.screen import say

    say(text, seconds)


def _why(exc: Exception) -> str:
    """An exception as one line for the user."""
    # str(KeyError("x")) is "'x'"
    error = str(exc.args[0] if isinstance(exc, KeyError) and exc.args else exc)
    error = error or type(exc).__name__
    if not isinstance(exc, (ValueError, KeyError, OSError)):
        error = f"{type(exc).__name__}: {error} (this looks like a bug in CloverBin)"
    return error


def _brief(key: str, work, follow: tuple[str, str] | None = None) -> int:
    """A short command: one moving line while it works, one line when it is done."""
    from cloverbin.progress import Reporter, stage

    mode = _progress_mode("auto")
    with Reporter("live" if mode == "live" else "off", brief=True) as reporter:
        with stage(key) as st:
            text = work()
        warnings = reporter.warnings
    _say(text, st.seconds)
    for warning in warnings:
        print(f" !  {warning}", file=sys.stderr)
    if follow and sys.stdout.isatty():
        print(f"\n Next: {follow[0]}\n   {follow[1]}\n")
    return 0


def _reported(args, argv: list[str], work, show, resume: str = "", **reporter_options) -> int:
    """A long command: `work(command)` with its progress and log, then its summary or its error.

    `work` returns the summary dictionary; `show` prints it for people (`--json`: as JSON).
    `resume` tells how to go on after an interruption.
    """
    from cloverbin.progress import Reporter

    log = Path(args.out) / "cloverbin.log"
    command = shlex.join(["cloverbin", *argv])
    error = ""
    code = 0
    with Reporter(_progress_mode(args.progress), log, **reporter_options) as reporter:
        reporter.line(f"CloverBin {__version__}, {args.threads} threads, output in {args.out}")
        reporter.line(f"command: {command}")
        if args.threads == 1 and _cpus() > 2:
            reporter.warn(f"Using 1 of {_cpus()} CPU threads. --threads {_cpus()} would be "
                          "faster.")  # fmt: skip
        try:
            summary = work(command)
        except KeyboardInterrupt:
            code, error = 130, "interrupted"
        except Exception as exc:
            code, error, trace = 1, _why(exc), traceback.format_exc()
        if code:
            reporter.abort()
            reporter.line(f"FAILED: {error}")
            if code == 1:
                reporter.log_only(trace)
        else:
            reporter.line("complete")
        step = reporter.failed
    if code:
        if args.json:
            print(json.dumps({"status": "failed", "step": step, "error": error, "log": str(log)}))
        where = f' in "{step}"' if step else ""
        print(f"\n ✖ CloverBin stopped{where}: {error}\n   Details: {log}", file=sys.stderr)
        if code == 130 and resume:
            print(f"   {resume}", file=sys.stderr)
        return code
    if args.json:
        json.dump({"status": "complete", **summary, "log": str(log)}, sys.stdout, indent=1)
        sys.stdout.write("\n")
    else:
        outputs = summary["outputs"] | {str(log): "every step with its time"}
        show(summary | {"outputs": outputs})
    return 0


def _run(args, parser: argparse.ArgumentParser, argv: list[str]) -> int:
    """`cloverbin run`."""
    config_path = _config_path(args.config, parser)
    for name in ("contigs", "depth", "split_depth", "taxonomy", "features", "reads"):
        path = getattr(args, name)
        if path and not Path(path).is_file():
            parser.error(f"--{name.replace('_', '-')}: no such file: {path}")

    def work(command: str) -> dict:
        from cloverbin.pipeline import Config

        config = Config.from_yaml(config_path)
        if args.reassemble:
            config = dataclasses.replace(config, reassemble="own")
        return run(
            args.contigs, args.depth, config, args.out,
            refs_dir=args.refs, cache_dir=args.cache, threads=args.threads,
            separator=args.separator, taxonomy_path=args.taxonomy, features_path=args.features,
            split_depth_path=args.split_depth, reads_path=args.reads,
            fastas=not args.no_fasta, command=command,
        ).summary  # fmt: skip

    def show(summary: dict) -> None:
        from cloverbin.screen import print_summary

        print_summary(summary)

    return _reported(args, argv, work, show)


def _map(args, parser: argparse.ArgumentParser, argv: list[str]) -> int:
    """`cloverbin map`."""
    from cloverbin.mapping import map_reads, parse_reads

    if not Path(args.contigs).is_file():
        parser.error(f"--contigs: no such file: {args.contigs}")
    if args.reads and not Path(args.reads).is_file():
        parser.error(f"--reads: no such file: {args.reads}")
    try:
        reads = parse_reads(args.samples, args.reads)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))

    def work(command: str) -> dict:
        return map_reads(args.contigs, reads, args.out, separator=args.separator,
                         read_length=args.read_length, threads=args.threads,
                         command=command)  # fmt: skip

    def show(summary: dict) -> None:
        from cloverbin.screen import print_map

        print_map(summary)

    return _reported(args, argv, work, show, eta_from=0.1,
                     resume="To go on, repeat the command: samples that are finished are "
                            "kept.")  # fmt: skip


def _show(folder: Path, as_json: bool, parser: argparse.ArgumentParser) -> int:
    """`cloverbin show`: a finished folder's summary, or the end of an unfinished one's log."""
    from cloverbin.screen import print_map, print_summary

    log = folder / "cloverbin.log"
    for name in ("run.json", "map.json"):
        if not (folder / name).is_file():
            continue
        summary = json.loads((folder / name).read_text()).get("summary")
        if summary is None:
            parser.error(f"{folder / name} was written by an older version, without a summary")
        if as_json:
            print(json.dumps({"status": "complete", **summary, "log": str(log)}, indent=1))
            return 0
        if name == "map.json":
            print_map(summary)
            return 0
        rows, info = [], folder / "bin_info.tsv"
        if info.is_file():
            head, *lines = (x.split("\t") for x in info.read_text().splitlines())
            rows = [dict(zip(head, x, strict=True)) for x in lines]
        print_summary(summary, bin_rows=rows)
        return 0
    if not log.is_file():
        parser.error(f"{folder} is not an output folder of cloverbin run or cloverbin map")
    lines = log.read_text(errors="replace").splitlines()
    failed = next((x.split("FAILED: ", 1)[1] for x in reversed(lines) if " FAILED: " in x), None)
    status = "failed" if failed else "unfinished"
    if as_json:
        print(json.dumps({"status": status, "error": failed, "log": str(log),
                          "log_tail": lines[-10:]}, indent=1))  # fmt: skip
        return 1
    if failed:
        print(f" ✖ This run failed: {failed}")
    else:
        print(" … Not finished: still working, or stopped from outside. The end of its log:")
        print("\n".join("   " + x for x in lines[-10:]))
    print(f"   Log: {log}")
    return 1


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
