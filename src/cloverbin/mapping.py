"""Every sample's reads mapped to all contigs, and their depth: `cloverbin map`.

Purpose. One command from reads to the two tables `cloverbin run` needs. It runs strobealign
(an external program) with the options the depth model needs, reads its SAM as it comes
(`cloverbin.depth.run_sample`) and joins the samples' columns.

Inputs: the joined contigs (`cloverbin contigs`) and each sample's read files: a pair, or one
file of interleaved or single reads.

Outputs, in the output folder:
- `depth.tsv.gz` and `halves.tsv.gz`: the depth table and the split depth table;
- `samples/<sample>.*`: each sample's own files (`cloverbin.depth`);
- `reads.tsv`: the reads table `cloverbin run --reassemble --reads` takes;
- `map.json`: the record, with the summary; written last, so it exists only when all is done.

Method.
- One index for all samples, at their mean read length, in the output folder (deleted at the
  end; it is several times the contigs' size).
- `-N -1 --st 1.0 -M 200`: every placement as good as the best one is reported. Unmapped reads
  are kept in the SAM (no `-U`), so the share of reads that map is known. The depth ignores
  them. strobealign 0.20.0 also crashes with `-U` on a pair that has no record to report.
- A finished sample is kept when the command is repeated with the same contigs, read files (by
  path, size and time) and options, so an interrupted run resumes.
- The number of reads, for the progress bar, is estimated from the first 8 MB of each file.

`Landing` is the live picture's data: how deep the reads of each sample cover each assembly so
far, in cells of equal length along its contigs.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import re
import shlex
import shutil
import subprocess
import tempfile
import time
import zlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import numpy as np

from cloverbin import __version__, progress
from cloverbin.depth import assembly_codes, merge_halves, merge_tables, run_sample

OPTIONS = ("-N", "-1", "--st", "1.0", "-M", "200")
GZIP = b"\x1f\x8b"  # a gzipped file's first bytes
PEEK_BYTES = 8 << 20  # text read from a reads file to estimate its number of reads
CHUNK_BYTES = 1 << 23  # SAM parsed at a time: several updates a second
PICTURE_COLUMNS = 54  # cells and gaps of the live picture
LOW_MAPPED = 0.5  # under this share of mapped reads, the user is told


# --- the input ---------------------------------------------------------------------------


def parse_reads(items: Sequence[str], table: str | Path | None = None) -> dict[str, tuple]:
    """sample -> its read files, from `SAMPLE=R1[,R2]` items and a reads table."""
    from cloverbin.reassemble import read_reads_table

    reads = dict(read_reads_table(table)) if table else {}
    for item in items:
        name, sep, files = item.partition("=")
        files = tuple(files.split(","))
        if not sep or not name or not all(files) or len(files) > 2:
            raise ValueError(f"{item!r} is not SAMPLE=READS_1,READS_2 (or SAMPLE=READS)")
        if name in reads:
            raise ValueError(f"sample {name!r} is given twice")
        reads[name] = files
    if not reads:
        raise ValueError("no reads: give SAMPLE=READS_1,READS_2 for each sample, or --reads TABLE")
    for name, files in reads.items():
        if not re.fullmatch(r"[A-Za-z0-9._-]+", name):
            raise ValueError(f"sample name {name!r}: use letters, digits, '.', '_' and '-' only")
        if len(set(files)) != len(files):
            raise ValueError(f"sample {name!r}: the same file is given for both mates")
        for path in files:
            if not Path(path).is_file():
                raise FileNotFoundError(f"sample {name!r}: no such file: {path}")
    return reads


@dataclass(frozen=True)
class Peek:
    """What the start of a sample's reads tells: their mean length and roughly how many."""

    length: float
    templates: float  # pairs, or single reads
    paired: bool


def _opening(path: Path) -> tuple[bytes, int]:
    """The first `PEEK_BYTES` or so of a file's text, and how many bytes of the file hold it."""
    with open(path, "rb") as raw:
        packed = raw.read(2) == GZIP
        raw.seek(0)
        if not packed:
            text = raw.read(PEEK_BYTES)
            return text, len(text)
        parts, size, member = [], 0, zlib.decompressobj(31)
        try:
            while size < PEEK_BYTES and (block := raw.read(1 << 16)):
                while block:
                    if member.eof:  # a gzipped file may hold several, one after the other
                        member = zlib.decompressobj(31)
                    parts.append(member.decompress(block))
                    size += len(parts[-1])
                    block = member.unused_data.lstrip(b"\0")
        except zlib.error as exc:
            raise ValueError(f"{path}: damaged gzip file ({exc})") from None
        if raw.tell() == path.stat().st_size and not member.eof:
            raise ValueError(f"{path}: the gzip file ends too early (an incomplete download?)")
        return b"".join(parts), raw.tell()


def peek_reads(files: Sequence[str | Path]) -> Peek:
    """Estimate a sample's reads from the start of its first file."""
    path = Path(files[0])
    size = path.stat().st_size
    text, used = _opening(path)
    whole = used == size
    lines = text.split(b"\n")
    if text[:1] == b"@":
        records = text.count(b"\n") / 4
        seqs, names = lines[1:8000:4], lines[0:8:4]
    elif text[:1] == b">":
        records = text.count(b"\n>") + 1
        seqs = [x for x in lines[:8000] if x and not x.startswith(b">")]
        names = [x for x in lines[:100] if x.startswith(b">")][:2]
    else:
        raise ValueError(f"{path}: not a FASTQ or FASTA file" if text else f"{path}: no reads")
    length = float(np.mean([len(s.rstrip()) for s in seqs])) if seqs else 0.0
    if not length:
        raise ValueError(f"{path}: no reads")
    total = records if whole else records * size / max(used, 1)
    stems = [re.sub(rb"/[12]$", b"", n.split()[0]) for n in names if n.split()]
    interleaved = len(files) == 1 and len(stems) == 2 and stems[0] == stems[1]
    paired = interleaved or len(files) == 2
    return Peek(length, max(1.0, total / 2 if interleaved else total), paired)


@dataclass(frozen=True)
class Contigs:
    """The reference's contigs, in order."""

    names: list[str]
    lengths: np.ndarray
    sha256: str


def scan_contigs(path: str | Path) -> Contigs:
    """Contig names and lengths, and the file's SHA-256 (of the text, if it is gzipped)."""
    path = Path(path)
    st = progress.current()
    digest = hashlib.sha256()
    names: list[str] = []
    lengths: list[int] = []
    n = 0
    with open(path, "rb") as raw:
        packed = raw.read(2) == GZIP
        raw.seek(0)
        st.total(path.stat().st_size)
        st.watch(raw.tell)
        for line in gzip.GzipFile(fileobj=raw) if packed else raw:
            digest.update(line)
            if line[:1] == b">":
                if names:
                    lengths.append(n)
                fields = line[1:].split()
                if not fields:
                    raise ValueError(f"{path}: empty FASTA header")
                names.append(fields[0].decode())
                n = 0
            elif names:
                n += len(line.strip())
            elif line.strip():
                raise ValueError(f"{path}: not a FASTA file")
        st.watch(None)
    if not names:
        raise ValueError(f"{path}: no contigs")
    lengths.append(n)
    return Contigs(names, np.array(lengths, dtype=np.int64), digest.hexdigest())


# --- strobealign -------------------------------------------------------------------------


def mapper_version() -> str:
    """`strobealign 0.20.0`; tells how to install it if it is missing."""
    if shutil.which("strobealign") is None:
        raise FileNotFoundError("strobealign is not installed (or not on the PATH); install it "
                                "with: conda install -c bioconda strobealign")  # fmt: skip
    done = subprocess.run(["strobealign", "--version"], capture_output=True, text=True)
    return f"strobealign {(done.stdout or done.stderr).split()[-1]}"


class MapperError(OSError):
    """strobealign failed; the message says how."""


class SamStream:
    """The SAM a mapper writes, as a readable stream that ends only if the mapper succeeded.

    A mapper that dies leaves a shorter SAM that still parses; so at the end of the stream the
    exit code is checked, before anything is made of it.
    """

    def __init__(self, command: Sequence[str]):
        self.command = list(command)
        self.messages = tempfile.TemporaryFile()  # noqa: SIM115 (closed in __exit__)
        self.process = subprocess.Popen(self.command, stdout=subprocess.PIPE,
                                        stderr=self.messages, bufsize=1 << 20)  # fmt: skip

    def __enter__(self) -> SamStream:
        return self

    def __exit__(self, *exc) -> None:
        if self.process.poll() is None:
            self.process.kill()
        self.process.stdout.close()
        self.process.wait()
        self.messages.close()

    def said(self) -> str:
        self.messages.seek(0)
        return self.messages.read().decode(errors="replace").strip()

    def _check(self) -> None:
        if self.process.wait() != 0:
            raise MapperError(_failure(self.command, self.process.returncode, self.said()))

    def readline(self) -> bytes:
        line = self.process.stdout.readline()
        if not line:
            self._check()
        return line

    def read(self, n: int) -> bytes:
        block = self.process.stdout.read(n)
        if not block:
            self._check()
        return block


def _failure(command: Sequence[str], code: int, said: str) -> str:
    """What went wrong, for the user; the mapper's own words go to the log."""
    progress.log(f"{shlex.join(command)}\n{said}")
    if re.search(r"UnexpectedEof|fastq\.rs|corrupt", said):  # it was in the middle of the reads
        files = " or ".join(command[command.index("-M") + 3 :])
        return (f"strobealign could not read {files} to the end: the file is damaged, or its "
                "download was not complete")  # fmt: skip
    lines = [x.strip() for x in said.splitlines() if x.strip()]
    at = next((i for i, x in enumerate(lines) if re.search(r"error|panicked|invalid", x, re.I)), -1)
    # a crash says where on one line and why on the next
    why = " ".join(lines[at : at + 2] if at >= 0 and lines[at].endswith(":") else lines[at:][:1])
    return f"strobealign stopped with exit code {code}: {why or 'no message'}"


def build_index(contigs: Path, folder: Path, read_length: int, threads: int) -> Path:
    """strobealign's index of `contigs` in `folder`; returns the reference to map to.

    It is made in a partial folder first, so that a stopped run leaves no half index behind.
    """
    with open(contigs, "rb") as fh:  # strobealign tells a gzipped file by its name
        reference = folder / ("contigs.fna.gz" if fh.read(2) == GZIP else "contigs.fna")
    note = folder / "made-for.json"
    made_for = json.dumps({"contigs": str(contigs.resolve()), "read_length": read_length,
                           "stamp": _stamp(contigs)})  # fmt: skip
    if note.exists() and note.read_text() == made_for:
        return reference
    partial = folder.with_name(folder.name + ".partial")
    for old in (folder, partial):
        shutil.rmtree(old, ignore_errors=True)
    partial.mkdir(parents=True)
    (partial / reference.name).symlink_to(contigs.resolve())
    command = ["strobealign", "-t", str(threads), "-i", "-r", str(read_length),
               str(partial / reference.name)]  # fmt: skip
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode != 0:
        raise MapperError(_failure(command, done.returncode, done.stderr))
    progress.log(done.stderr)
    (partial / note.name).write_text(made_for)
    partial.rename(folder)
    return reference


def _stamp(path: str | Path) -> list:
    info = Path(path).stat()
    return [info.st_size, info.st_mtime_ns]


# --- the live picture ----------------------------------------------------------------------


class Landing:
    """How deep each sample's reads cover each assembly so far (the display's `coverage`)."""

    def __init__(self, contigs: Contigs, separator: str | None):
        codes = assembly_codes(contigs.names, separator)
        firsts = np.unique(codes, return_index=True)[1]
        self.assemblies = [contigs.names[i].split(separator, 1)[0] if separator else "contigs"
                           for i in firsts]  # fmt: skip
        n = len(self.assemblies)
        bp = np.maximum(np.bincount(codes, weights=contigs.lengths), 1)
        start = np.concatenate([[0], np.cumsum(contigs.lengths)[:-1]])
        within = start - start[firsts][codes] + contigs.lengths / 2  # a contig's place in its own
        if 2 * n <= PICTURE_COLUMNS:  # some cells for each assembly
            self.per = min(20, PICTURE_COLUMNS // n - 1)
            place = np.minimum((within / bp[codes] * self.per).astype(np.int64), self.per - 1)
            self.cell = codes * self.per + place
            self.cells = n * self.per
        else:  # several assemblies to a cell
            self.per = 0
            self.cells = min(n, PICTURE_COLUMNS)
            self.cell = codes.astype(np.int64) * self.cells // n
        self.bp = np.maximum(np.bincount(self.cell, weights=contigs.lengths, minlength=self.cells),
                             1)  # fmt: skip
        self.rows: list[dict] = []
        self._next = 0.0

    def open(self, sample: str) -> None:
        self.rows.append({"sample": sample, "depth": [0.0] * self.cells, "mapped": None,
                          "templates": 0, "done": False})  # fmt: skip
        self._next = 0.0

    def seen(self, templates: int, unmapped: int, half_bases: np.ndarray) -> None:
        """`cloverbin.depth.sam_classes` calls this after each chunk of a sample's SAM."""
        row = self.rows[-1]
        row["templates"] = templates
        row["mapped"] = 1 - unmapped / templates if templates else None
        now = time.perf_counter()
        if now >= self._next:
            self._draw(half_bases)
            took = time.perf_counter() - now
            self._next = now + max(0.15, 20 * took)  # at most a twentieth of the time

    def _draw(self, half_bases: np.ndarray) -> None:
        bases = np.bincount(self.cell, weights=half_bases.sum(axis=1), minlength=self.cells)
        self.rows[-1]["depth"] = (bases / self.bp).tolist()

    def close(self, stats: Mapping) -> None:
        self.rows[-1] |= {"done": True, "mapped": mapped_share(stats)}

    def picture(self) -> dict:
        return {"kind": "coverage", "assemblies": self.assemblies, "per": self.per,
                "rows": list(self.rows)}  # fmt: skip


def mapped_share(stats: Mapping) -> float:
    return 1 - stats["unmapped_templates"] / stats["templates"] if stats["templates"] else 0.0


# --- the command -----------------------------------------------------------------------------


def map_reads(
    contigs_path: str | Path,
    reads: Mapping[str, tuple],
    out_dir: str | Path,
    *,
    separator: str | None = None,
    read_length: int | None = None,
    threads: int = 1,
    command: str | None = None,
) -> dict:
    """Map every sample and write the depth tables into `out_dir`; returns the summary."""
    started = time.perf_counter()
    out = Path(out_dir)
    (out / "samples").mkdir(parents=True, exist_ok=True)
    (out / "map.json").unlink(missing_ok=True)
    contigs_path = Path(contigs_path)
    version = mapper_version()
    progress.plan({"check": 1, "index": 4, "map": 90, "merge": 1})

    with progress.stage("check") as st:
        peeks = {}
        for name, files in reads.items():
            st.note(f"the first reads of {name}")
            peeks[name] = peek_reads(files)
        st.note("the contigs")
        contigs = scan_contigs(contigs_path)
        warnings = _check_names(contigs.names, reads, separator)
        for text in warnings:
            progress.warn(text)
        landing = Landing(contigs, separator)
        lengths = [p.length for p in peeks.values()]
        read_length = read_length or round(float(np.mean(lengths)))
        bp = int(contigs.lengths.sum())
        size = f"{progress.count(len(contigs.names), 'contig')} · {progress.bases(bp)}"
        progress.facts(f"{progress.count(len(reads), 'sample')} · {size}")
        st.done(f"{size}, reads of about {read_length} bp")

    def recipe(name: str) -> dict:
        return {"contigs_sha256": contigs.sha256, "separator": separator, "mapper": version,
                "options": list(OPTIONS), "read_length": read_length,
                "reads": [[str(Path(f).resolve()), *_stamp(f)] for f in reads[name]]}  # fmt: skip

    finished = {name: s for name in reads if (s := _finished(out, name, recipe(name)))}
    to_do = [name for name in reads if name not in finished]
    # Seconds on a laptop, only to weigh the steps: per Mb of contigs, and per million reads.
    expected = {n: peeks[n].templates for n in to_do}
    progress.plan_weights({
        "check": 0.02 * bp / 1e6, "index": 0.03 * bp / 1e6 if to_do else 0,
        "map": 20 * sum(expected.values()) / 1e6 + 1,
        "merge": 6e-6 * len(contigs.names) * len(reads),
    })  # fmt: skip

    with progress.stage("index") as st:
        if to_do:
            reference = build_index(contigs_path, out / "index", read_length, threads)
            st.done(f"ready for {read_length} bp reads")
        else:
            st.skip()
            st.done("not needed, every sample is mapped already")

    stats = dict(finished)
    with progress.stage("map") as st:
        st.total(sum(expected.values()) or 1)
        st.detail(landing.picture)
        for k, name in enumerate(to_do, start=1):
            unit = "read pairs" if peeks[name].paired else "reads"
            lead = f"{name}, sample {k} of {len(to_do)}: "
            st.note(lead + "loading the index")
            landing.open(name)
            row, about = landing.rows[-1], expected[name]
            st.watch(lambda row=row, about=about: min(row["templates"], 0.98 * about))

            def seen(done, unmapped, half, lead=lead, about=about, unit=unit, row=row):
                landing.seen(done, unmapped, half)
                st.note(f"{lead}{rounded(done)} of about {rounded(max(about, done))} {unit}, "
                        f"{percent(row['mapped'])} mapped")  # fmt: skip

            files = [str(f) for f in reads[name]]
            how = ["-p"] if len(files) == 1 else []
            call = ["strobealign", "-t", str(threads), "--use-index", "-r", str(read_length),
                    *how, *OPTIONS, str(reference), *files]  # fmt: skip
            with SamStream(call) as sam:
                stats[name] = run_sample(
                    sam, name, out / "samples" / name, separator, threads=threads, halves=True,
                    record={"mapping": recipe(name)}, chunk_bytes=CHUNK_BYTES, seen=seen,
                )  # fmt: skip
                progress.log(sam.said())
            landing.close(stats[name])
            st.watch(None)
            st.advance(about)
        again = f", {len(finished)} from an earlier run" if finished else ""
        templates = sum(s["templates"] for s in stats.values())
        placed = templates - sum(s["unmapped_templates"] for s in stats.values())
        unit = "read pair" if all(p.paired for p in peeks.values()) else "read"
        st.done(f"{progress.count(templates, unit)}, {percent(placed / max(templates, 1))} "
                f"mapped{again}")  # fmt: skip

    with progress.stage("merge") as st:
        merge_tables([out / "samples" / f"{n}.depth.tsv.gz" for n in reads], out / "depth.tsv.gz")
        merge_halves([out / "samples" / f"{n}.halves.tsv.gz" for n in reads],
                     out / "halves.tsv.gz")  # fmt: skip
        with open(out / "reads.tsv", "w") as fh:
            for name, files in reads.items():
                fh.write("\t".join([name, *(str(Path(f).resolve()) for f in files)]) + "\n")
        shutil.rmtree(out / "index", ignore_errors=True)
        st.done(f"{progress.count(len(reads), 'sample')} in one table")

    rows = [_sample_row(name, stats[name], peeks[name].paired, bp) for name in reads]
    notes = warnings + _notes(rows)
    outputs = {
        str(out / "depth.tsv.gz"): "depth of every contig in every sample",
        str(out / "halves.tsv.gz"): "the same for each contig's two halves",
        str(out / "reads.tsv"): "the reads table, for cloverbin run --reassemble",
        str(out / "map.json"): "the full record, for scripts and AI agents",
    }
    summary = {
        "kind": "map", "samples": rows, "contigs": len(contigs.names),
        "seconds": round(progress.elapsed() or time.perf_counter() - started, 1),
        "notes": notes, "outputs": outputs,
        "next": {"why": "bin the contigs",
                 "command": _run_command(contigs_path, out, separator, threads)},
    }  # fmt: skip
    record = {
        "cloverbin_version": __version__, "status": "complete",
        "finished": datetime.now().astimezone().isoformat(timespec="seconds"),
        "command": command, "summary": summary, "mapper": version, "options": list(OPTIONS),
        "read_length": read_length, "contigs_sha256": contigs.sha256, "separator": separator,
        "samples": {name: stats[name] for name in reads},
    }  # fmt: skip
    (out / "map.json").write_text(json.dumps(record, indent=1) + "\n")
    return summary


def _finished(out: Path, name: str, recipe: dict) -> dict | None:
    """A sample's statistics from an earlier run with the same input and options."""
    record = out / "samples" / f"{name}.json"
    try:
        stats = json.loads(record.read_text())
    except (OSError, ValueError):
        return None
    files = all((out / "samples" / f"{name}.{k}.tsv.gz").exists() for k in ("depth", "halves"))
    return stats if files and stats.get("mapping") == recipe else None


def _check_names(names: Sequence[str], reads: Mapping, separator: str | None) -> list[str]:
    """Warnings if the contigs' sample names and the reads' do not go together."""
    if separator is None:
        if len(reads) > 1 and all(any(c.startswith(s) for s in reads) for c in names):
            return ["The contig names start with the samples' names. For contigs joined by "
                    "cloverbin contigs, add --separator C here and in cloverbin run."]  # fmt: skip
        return []
    assembled = list(dict.fromkeys(c.split(separator, 1)[0] for c in names))
    if not set(assembled) & set(reads):
        raise ValueError(
            f"no sample has both reads and contigs: the reads are of {_some(list(reads))}, the "
            f"contigs (up to the separator {separator!r}) of {_some(assembled)}"
        )
    warnings = []
    if no_reads := [s for s in assembled if s not in reads]:
        warnings.append(f"No reads were given for {_some(no_reads)}, whose contigs are in the "
                        "file. cloverbin run needs every sample's own reads.")  # fmt: skip
    if no_contigs := [s for s in reads if s not in assembled]:
        warnings.append(f"{_some(no_contigs)}: reads but no contigs. Their depth still helps to "
                        "bin the other samples.")  # fmt: skip
    return warnings


def _some(names: Sequence[str], n: int = 4) -> str:
    more = f" and {len(names) - n} more" if len(names) > n else ""
    return ", ".join(names[:n]) + more


def _sample_row(name: str, stats: Mapping, paired: bool, bp: int) -> dict:
    """A sample in the summary: how much maps, to its own contigs and to other samples'.

    Without a separator nothing says whose a contig is: `depth` is then over all `bp`.
    """
    per = stats.get("per_assembly", {})
    own = per.get(name)
    others = {s: a["share"] for s, a in per.items() if s != name}
    closest = max(others, key=others.get) if others else None
    return {"sample": name, "reads": stats["templates"], "paired": paired,
            "mapped": round(mapped_share(stats), 6),
            "depth": own["depth"] if own else None if per else round(stats["bases"] / bp, 3),
            "own_share": own["share"] if own else None,
            "closest": closest, "closest_share": others.get(closest)}  # fmt: skip


def _notes(rows: Sequence[Mapping]) -> list[str]:
    notes = []
    for r in rows:
        if r["mapped"] < LOW_MAPPED:
            notes.append(f"Only {percent(r['mapped'])} of {r['sample']}'s reads map to the "
                         "contigs. The rest of the sample was not assembled, or these are not the "
                         "reads the contigs came from.")  # fmt: skip
        if r["own_share"] is not None and (r["closest_share"] or 0) > r["own_share"] + 0.25:
            notes.append(f"{r['sample']}'s reads fit {r['closest']}'s contigs better than its own "
                         f"({percent(r['closest_share'])} against {percent(r['own_share'])}). That "
                         "happens to a sample with few reads; otherwise, check that the files of "
                         "two samples are not swapped.")  # fmt: skip
    return notes


def _run_command(contigs: Path, out: Path, separator: str | None, threads: int) -> str:
    parts = ["cloverbin", "run", "--contigs", str(contigs), "--depth", str(out / "depth.tsv.gz"),
             "--split-depth", str(out / "halves.tsv.gz")]  # fmt: skip
    parts += ["--separator", separator] if separator else []
    parts += ["--threads", str(threads), "--out", "bins-out"]
    return shlex.join(parts)


def rounded(n: float) -> str:
    """A count for a moving line: 950, 12,300, 1.25 million."""
    if n >= 1e6:
        return f"{n / 1e6:.2f} million"
    return f"{round(n, -2):,.0f}" if n >= 1000 else f"{n:.0f}"


def percent(share: float | None) -> str:
    """Never rounds up to all of it: 99.8% is >99%."""
    if share is None:
        return "?"
    return ">99%" if 0.99 < share < 1 else f"{share:.0%}"
