"""Reading and writing the binner's inputs and outputs.

Inputs are an assembly (FASTA, optionally gzipped) and a depth table (TSV: one
row per contig, one column per sample). The output is a binning: a TSV mapping
each binned contig to a bin label. Unbinned contigs are simply absent.
`write_bin_fastas` also writes each bin's contigs as one FASTA file (`<bin>.fa`, per
sample with a separator: `<sample>_<bin>.fa`).

`join_assemblies` makes the multi-split input from per-sample assemblies: one FASTA
whose ids are `<sample><separator><contig id>`, each sample one block.
"""

from __future__ import annotations

import gzip
import re
from collections import OrderedDict
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np


def _open_text(path: str | Path):
    path = Path(path)
    if path.suffix == ".gz":
        return gzip.open(path, "rt")
    return open(path)


def read_fasta(path: str | Path) -> Iterator[tuple[str, str]]:
    """Yield (record id, uppercase sequence) pairs from a FASTA file.

    The id is the header up to the first whitespace. Raises ValueError on
    sequence data before the first header or on a duplicate id.
    """
    seen: set[str] = set()
    name: str | None = None
    chunks: list[str] = []
    with _open_text(path) as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            if line.startswith(">"):
                if name is not None:
                    yield name, "".join(chunks).upper()
                name = line[1:].split()[0] if len(line) > 1 else ""
                if not name:
                    raise ValueError(f"{path}: empty FASTA header")
                if name in seen:
                    raise ValueError(f"{path}: duplicate FASTA id {name!r}")
                seen.add(name)
                chunks = []
            else:
                if name is None:
                    raise ValueError(f"{path}: sequence before the first header")
                chunks.append(line)
    if name is not None:
        yield name, "".join(chunks).upper()


def join_assemblies(
    assemblies: Sequence[tuple[str, str | Path]], out: str | Path, separator: str = "C",
    min_length: int = 0,
) -> dict[str, int]:  # fmt: skip
    """Write per-sample assemblies as one multi-split FASTA; returns contigs per sample.

    Each contig's id becomes sample + separator + its own id, and each sample's contigs
    stay one block, as `cloverbin depth sample --separator` and `cloverbin run --separator`
    expect. Contigs shorter than `min_length` are left out. Sample names must be
    unique, non-empty and free of the separator (the id is split at its first one).
    """
    names = [name for name, _ in assemblies]
    for name in names:
        if not name or separator in name:
            raise ValueError(f"sample name {name!r} must be non-empty and free of {separator!r}")
    if len(set(names)) != len(names):
        raise ValueError("duplicate sample names")
    out = Path(out)
    partial = out.with_name(out.name + ".partial")
    opener = gzip.open if out.suffix == ".gz" else open
    counts: dict[str, int] = {}
    with opener(partial, "wt") as handle:
        for name, path in assemblies:
            counts[name] = 0
            for contig, seq in read_fasta(path):
                if len(seq) < min_length:
                    continue
                handle.write(f">{name}{separator}{contig}\n{seq}\n")
                counts[name] += 1
    partial.replace(out)
    return counts


@dataclass(frozen=True)
class DepthTable:
    """Per-contig mean read depth, one column per sample."""

    contigs: list[str]
    samples: list[str]
    values: np.ndarray  # shape (n_contigs, n_samples), float64

    def rows(self, ids: Iterable[str]) -> np.ndarray:
        """Return the depth rows for `ids`, in that order. Raises KeyError if any is missing."""
        index = {c: i for i, c in enumerate(self.contigs)}
        missing = [c for c in ids if c not in index]
        if missing:
            raise KeyError(
                f"{len(missing)} contigs missing from the depth table, e.g. {missing[0]!r}"
            )
        return self.values[[index[c] for c in ids]]


def read_depth(path: str | Path) -> DepthTable:
    """Read a depth TSV whose header is `contig_id<TAB>sample...`.

    Values must be finite and non-negative.
    """
    contigs: list[str] = []
    rows: list[list[float]] = []
    with _open_text(path) as handle:
        header = handle.readline().rstrip("\n").split("\t")
        if len(header) < 2:
            raise ValueError(f"{path}: depth table needs a contig column and at least one sample")
        samples = header[1:]
        for lineno, line in enumerate(handle, start=2):
            fields = line.rstrip("\n").split("\t")
            if len(fields) != len(header):
                raise ValueError(
                    f"{path}:{lineno}: expected {len(header)} fields, got {len(fields)}"
                )
            contigs.append(fields[0])
            rows.append([float(x) for x in fields[1:]])
    values = np.asarray(rows, dtype=np.float64).reshape(len(contigs), len(samples))
    if not np.all(np.isfinite(values)) or np.any(values < 0):
        raise ValueError(f"{path}: depth values must be finite and non-negative")
    if len(set(contigs)) != len(contigs):
        raise ValueError(f"{path}: duplicate contig ids")
    return DepthTable(contigs, samples, values)


def write_bins(path: str | Path, binning: Mapping[str, str]) -> None:
    """Write a binning as a two-column TSV with header `contig_id<TAB>bin_id`, sorted by bin."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as out:
        out.write("contig_id\tbin_id\n")
        for contig, label in sorted(binning.items(), key=lambda kv: (kv[1], kv[0])):
            out.write(f"{contig}\t{label}\n")


def bin_file_name(label: str) -> str:
    """A bin's FASTA file name: its label with characters other than letters, digits, '.', '_'
    and '-' replaced by '_', plus `.fa`."""
    return re.sub(r"[^A-Za-z0-9._-]", "_", label) + ".fa"


def write_bin_fastas(
    binning: Mapping[str, str],
    fasta_paths: Sequence[str | Path],
    out_dir: str | Path,
    separator: str | None = None,
    min_bp: int = 0,
    max_open: int = 128,
) -> int:
    """Write each bin's contigs to `out_dir/<bin>.fa` (`bin_file_name`); return the file count.

    With a sample `separator` (multi-split input), each bin is split by sample first and
    written as `<sample>_<bin>.fa`, as the benchmark harness scores bins: a bin of the pooled
    pass can hold one genome's contigs from several samples, and each sample's part is one
    genome copy. Files under `min_bp` (after the split) are removed again, as the harness
    leaves such bins unscored.

    The sequences are read, in one pass, from `fasta_paths` (the assembly, plus reassembled
    contigs if any). Earlier `.fa` files in `out_dir` are removed first, so the folder holds
    this binning only. At most `max_open` files are open at once (least recently used closed
    first; a multi-split input keeps each sample's contigs together, so reopening is rare).
    Raises ValueError if a binned contig is in none of the files, lacks the separator, or two
    labels share a file name.
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    target: dict[str, str] = {}
    for contig, label in binning.items():
        if separator is None:
            target[contig] = label
        elif separator in contig:
            target[contig] = f"{contig.split(separator, 1)[0]}_{label}"
        else:
            raise ValueError(f"contig {contig!r} has no sample separator {separator!r}")
    names: dict[str, str] = {}
    taken: set[str] = set()
    for label in sorted(set(target.values())):
        name = bin_file_name(label)
        if name in taken:
            raise ValueError(f"bin {label!r} and another share the file name {name}")
        names[label] = name
        taken.add(name)
    for old in out.glob("*.fa"):
        old.unlink()
    missing = set(target)
    size: dict[str, int] = dict.fromkeys(names, 0)
    handles: OrderedDict[str, object] = OrderedDict()
    try:
        for path in fasta_paths:
            for contig, seq in read_fasta(path):
                label = target.get(contig)
                if label is None or contig not in missing:
                    continue
                handle = handles.pop(label, None)
                if handle is None:
                    if len(handles) >= max_open:
                        handles.popitem(last=False)[1].close()
                    handle = open(out / names[label], "a")  # noqa: SIM115 (closed below or in finally)
                handles[label] = handle
                handle.write(f">{contig}\n")
                for i in range(0, len(seq), 80):
                    handle.write(seq[i : i + 80] + "\n")
                size[label] += len(seq)
                missing.discard(contig)
    finally:
        for handle in handles.values():
            handle.close()
    if missing:
        example = sorted(missing)[0]
        raise ValueError(f"{len(missing)} binned contigs are in no FASTA file (e.g. {example!r})")
    kept = 0
    for label, name in names.items():
        if size[label] < min_bp:
            (out / name).unlink()
        else:
            kept += 1
    return kept


def read_bins(path: str | Path) -> dict[str, str]:
    """Read a binning TSV (`contig_id<TAB>bin_id`, header optional).

    Also accepts the CAMI binning format, whose header lines start with '@'.
    Raises ValueError if a contig appears in two bins.
    """
    binning: dict[str, str] = {}
    with _open_text(path) as handle:
        for line in handle:
            if not line.strip() or line.startswith("@") or line.startswith("#"):
                continue
            fields = line.rstrip("\n").split("\t")
            if fields[0] == "contig_id":
                continue
            if len(fields) < 2:
                raise ValueError(f"{path}: expected contig and bin columns in {line!r}")
            contig, label = fields[0], fields[1]
            if contig in binning and binning[contig] != label:
                raise ValueError(f"{path}: contig {contig!r} is in two bins")
            binning[contig] = label
    return binning
