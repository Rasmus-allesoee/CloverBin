"""What a finished run found: one row per bin (`bin_info.tsv`) and the run's summary.

Inputs: the final binning, contig lengths, each contig's marker gene counts, and what
recruitment and reassembly did. Nothing here changes a bin.

- `bin_rows`: every written bin's size, marker-gene quality, tier and origin. The quality is
  the binner's own estimate from its marker panel (`cloverbin.select.quality`): the share of
  marker families present, and the share of extra copies. A rebuilt bin has the estimate its
  reassembly was chosen by.
- `tier`: near-complete (more than 90% complete, less than 5% contaminated), medium (more than
  50%, less than 10%) or low, the limits the benchmarks use.
- `count_tiers`: the number of bins per tier, for the display while the run works.
- `summarise`: the run in one small dictionary: what the terminal shows, what `--json` prints
  and what `run.json` holds under `summary`.
"""

from __future__ import annotations

import shlex
from collections import Counter, defaultdict
from collections.abc import Collection, Mapping, Sequence
from pathlib import Path

import numpy as np
from scipy import sparse

from cloverbin.io import bin_file_name
from cloverbin.select import n50, quality

TIERS = ("near-complete", "medium", "low")
COLUMNS = (
    "bin_id", "sample", "quality", "completeness", "contamination", "size_bp", "contigs", "n50",
    "origin", "recruited_contigs", "reassembled", "file",
)  # fmt: skip


def tier(completeness: float, contamination: float) -> str:
    if completeness > 90 and contamination < 5:
        return "near-complete"
    if completeness > 50 and contamination < 10:
        return "medium"
    return "low"


def count_tiers(binning: Mapping[str, str], ids: Sequence[str], counts) -> dict[str, int]:
    """Bins per tier; `counts` as for `bin_rows`. A bin with no contig in `ids` is low."""
    number: dict[str, int] = {}
    rows = np.array([number.setdefault(binning[c], len(number)) if c in binning else -1
                     for c in ids], dtype=np.int64)  # fmt: skip
    cols = np.flatnonzero(rows >= 0)
    member = sparse.csr_matrix((np.ones(len(cols), dtype=np.int64), (rows[cols], cols)),
                               shape=(len(number), len(ids)))  # fmt: skip
    copies = sparse.csr_matrix(member @ counts)
    copies.eliminate_zeros()
    present = np.diff(copies.indptr)
    extra = np.asarray(copies.sum(axis=1)).ravel() - present
    families = counts.shape[1]
    found = Counter(tier(100 * p / families, 100 * e / families)
                    for p, e in zip(present.tolist(), extra.tolist(), strict=True))  # fmt: skip
    found["low"] += len(set(binning.values())) - len(number)
    return {t: found[t] for t in TIERS}


def bin_rows(
    binning: Mapping[str, str],
    length_of: Mapping[str, int],
    separator: str | None = None,
    *,
    ids: Sequence[str] = (),
    counts=None,
    recruited: Collection[str] = (),
    rebuilt: Mapping[str, tuple[float, float]] | None = None,
    fastas: bool = True,
) -> list[dict]:
    """One dictionary per bin (keys `COLUMNS`), best first: by tier, then completeness.

    `counts` holds the marker gene copies per contig of `ids` and family (None: no quality).
    `rebuilt` gives the quality, (completeness, contamination), of bins that were reassembled.
    `separator` splits a contig's id into sample and contig (None: one unnamed sample).
    """
    members: dict[str, list[str]] = defaultdict(list)
    for contig, label in binning.items():
        members[label].append(contig)
    row_of = {c: i for i, c in enumerate(ids)}
    rebuilt = rebuilt or {}
    rows = []
    for label, contigs in members.items():
        sample = contigs[0].split(separator, 1)[0] if separator else ""
        lengths = np.array([length_of[c] for c in contigs], dtype=np.int64)
        level = completeness = contamination = None
        if label in rebuilt:
            completeness, contamination = rebuilt[label]
        elif counts is not None:
            index = [row_of[c] for c in contigs if c in row_of]
            q = quality(np.asarray(counts[index].sum(axis=0)).ravel(), counts.shape[1])
            completeness, contamination = q.completeness, q.contamination
        if completeness is not None:
            level = tier(completeness, contamination)
            completeness, contamination = round(completeness, 2), round(contamination, 2)
        own = label[len(sample) + 1 :] if sample and label.startswith(f"{sample}_") else label
        rows.append({
            "bin_id": label, "sample": sample, "quality": level, "completeness": completeness,
            "contamination": contamination, "size_bp": int(lengths.sum()),
            "contigs": len(contigs), "n50": n50(lengths),
            "origin": "co-assembly" if own.startswith("pooled_") else "sample",
            "recruited_contigs": sum(c in recruited for c in contigs),
            "reassembled": label in rebuilt,
            "file": f"bins/{bin_file_name(label)}" if fastas else None,
        })  # fmt: skip
    rank = {t: i for i, t in enumerate(TIERS)}
    rows.sort(key=lambda r: (rank.get(r["quality"], 3), -(r["completeness"] or 0), r["bin_id"]))
    return rows


def write_bin_info(path: str | Path, rows: Sequence[Mapping]) -> None:
    """`bin_info.tsv`: one line per bin; an empty field where there is nothing to tell."""
    with open(path, "w") as fh:
        fh.write("\t".join(COLUMNS) + "\n")
        for row in rows:
            cells = ["yes" if v is True else "no" if v is False else "" if v is None else str(v)
                     for v in (row[c] for c in COLUMNS)]  # fmt: skip
            fh.write("\t".join(cells) + "\n")


def summarise(
    rows: Sequence[Mapping],
    sample_bp: Mapping[str, int],
    stats: Mapping,
    *,
    outputs: Mapping[str, str],
    out_dir: str | Path,
    seconds: float,
    min_contig_length: int,
    min_bin_bp: int,
    threads: int = 1,
    warnings: Sequence[str] = (),
) -> dict:
    """The run in a few numbers (see the module docstring). `sample_bp`: all assembled bp."""
    rated = any(r["quality"] for r in rows) or (not rows and "markers" in stats)
    per = {s: Counter() for s in sample_bp}
    for r in rows:
        per[r["sample"]].update({"bins": 1, "bp_binned": r["size_bp"], r["quality"] or "": 1})
    samples = [
        {"sample": s, "bins": c["bins"], **({t: c[t] for t in TIERS} if rated else {}),
         "bp": int(sample_bp[s]), "bp_binned": int(c["bp_binned"])}
        for s, c in per.items()
    ]  # fmt: skip
    fastas = any(r["file"] for r in rows)
    follow = None
    if fastas:
        out = Path(out_dir)
        follow = {
            "why": "check the quality with CheckM2 (above it is estimated from marker genes)",
            "command": f"checkm2 predict --input {shlex.quote(str(out / 'bins'))} --extension fa "
                       f"--output-directory {shlex.quote(str(out / 'checkm2'))} "
                       f"--threads {threads}",
        }  # fmt: skip
    return {
        "kind": "run",
        "bins": len(rows),
        "quality": {t: sum(r["quality"] == t for r in rows) for t in TIERS} if rated else None,
        "samples": samples,
        "contigs": stats["contigs_total"],
        "contigs_binned": stats["contigs_binned"],
        "seconds": round(seconds, 1),
        "notes": [*warnings, *_notes(rows, samples, stats, min_contig_length, min_bin_bp)],
        "outputs": dict(outputs),
        "next": follow,
    }


def _notes(rows, samples, stats, min_contig_length: int, min_bin_bp: int) -> list[str]:
    """What the user should know about this result, in plain words; usually nothing."""
    notes = []
    kb = f"{min_contig_length / 1000:g} kb"
    short = 1 - stats["bp_eligible"] / stats["bp_total"] if stats["bp_total"] else 0.0
    if not rows:
        if not stats["contigs_eligible"]:
            why = f"no contig reaches {kb}, the shortest that can start a bin"
        elif "markers" in stats and not stats["markers"]["copies"]:
            why = "no marker genes were found, so no genome could be recognised"
        else:
            why = (f"no group of contigs had enough marker genes and {min_bin_bp / 1000:g} kb of "
                   "sequence")  # fmt: skip
        notes.append(f"No bins: {why}.")
    if short > 0.5:
        notes.append(f"{short:.0%} of the assembled bases are in contigs under {kb}, too short to "
                     "start a bin. A deeper assembly would give more genomes.")  # fmt: skip
    if len(samples) > 1:
        empty = [s["sample"] for s in samples if not s["bins"]]
        if empty and rows:
            names = ", ".join(empty[:5]) + (f" and {len(empty) - 5} more" if len(empty) > 5 else "")
            notes.append(f"No bins in {names}.")
    if stats.get("samples") == 1 and "markers" in stats:
        notes.append("Only one sample's reads were used. Depth across several samples, and their "
                     "overlapping contigs, usually give more genomes.")  # fmt: skip
    return notes
