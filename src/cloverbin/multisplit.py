"""Multi-split binning: keep candidate bins within one sample (E051).

Purpose: a multi-split dataset is several samples' assemblies concatenated, with
each sample's reads mapped once to the concatenation, and contig ids prefixed by
their sample (`S6C123`, separator "C"). A genome assembled in several samples
then has a copy in each. A bin that mixes those copies carries every marker
gene several times, which marker-based selection reads as contamination. So
candidates must be split by sample before they are scored, and each sample is
its own selection problem.

The architecture is split-and-cluster (`Config.multisplit`; SemiBin2's
`multi_easy_bin`): features over all samples, then a graph and its clusterings
per sample. E051 also had cluster-and-split (VAMB's multi-split mode: one graph
and its clusterings over all samples, then every cluster split by sample).
E053 deleted it: its extra genomes did not pay for its runtime (Git keeps it).

The finished binning is split by sample too (`bins_by_sample`, D066): the pooled pass's bins
hold one genome's contigs from several samples, and each sample's part is one bin, named
`<sample>_<bin>`, as the harness scores bins. Parts under the smallest bin size are left out,
as the harness leaves them unscored.

Inputs: contig ids and the separator; Leiden label matrices (runs x contigs);
kNN edges; candidate pools; a binning with its contigs' lengths. Outputs: per-contig sample
codes, label matrices whose clusters never span samples, same-sample edges, the pool grouped
by sample, and the per-sample binning. With one sample every function but `bins_by_sample`
leaves its input as it is.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence

import numpy as np

MODES = ("off", "split-and-cluster")


def sample_index(ids: Sequence[str], separator: str | None) -> tuple[np.ndarray, tuple[str, ...]]:
    """Each contig's sample code (int32) and the sample names, in order of first appearance.

    The sample is the id up to the first separator ("S6C123" -> "S6"), as in
    the harness, SemiBin2 and VAMB. Without a separator every contig is in one
    sample named "".
    """
    if not separator:
        return np.zeros(len(ids), dtype=np.int32), ("",)
    codes = np.empty(len(ids), dtype=np.int32)
    names: dict[str, int] = {}
    for i, contig in enumerate(ids):
        if separator not in contig:
            raise ValueError(f"contig {contig!r} has no sample separator {separator!r}")
        codes[i] = names.setdefault(contig.split(separator, 1)[0], len(names))
    return codes, tuple(names)


def stack_labels(parts: Sequence[tuple[np.ndarray, np.ndarray]], n_runs: int, n: int) -> np.ndarray:
    """Split-and-cluster: per-sample label matrices in one matrix without shared labels.

    `parts` holds (contig indices, labels of shape runs x len(indices)) per sample.
    The first sample keeps its labels as they are; each later sample is shifted
    past the largest label so far in that run.
    """
    out = np.zeros((n_runs, n), dtype=np.int32)
    offset = np.zeros(n_runs, dtype=np.int64)
    for idx, labels in parts:
        if not len(idx):
            continue
        out[:, idx] = labels + offset[:, None]
        offset += labels.max(axis=1).astype(np.int64) + 1
    return out


def same_sample_edges(
    u: np.ndarray, v: np.ndarray, d: np.ndarray, samples: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The edges whose two contigs come from one sample."""
    keep = samples[u] == samples[v]
    return u[keep], v[keep], d[keep]


def pool_by_sample(
    pool: Sequence[tuple[str, np.ndarray]], samples: np.ndarray, n_samples: int
) -> list[list[tuple[str, np.ndarray]]]:
    """The pool's candidates grouped by sample, each group in pool order."""
    parts: list[list[tuple[str, np.ndarray]]] = [[] for _ in range(n_samples)]
    for name, members in pool:
        found = samples[members]
        if (found != found[0]).any():
            raise ValueError(f"candidate {name} mixes samples {np.unique(found).tolist()}")
        parts[int(found[0])].append((name, members))
    return parts


def bins_by_sample(
    binning: Mapping[str, str], separator: str, lengths: Mapping[str, int], min_bp: int
) -> dict[str, str]:
    """Each bin split by sample: {contig: "<sample>_<bin>"}, parts under `min_bp` left out.

    The sample is the id up to the first separator ("S6C123" -> "S6"). Raises ValueError for
    a binned contig without the separator.
    """
    parts: dict[str, list[str]] = defaultdict(list)
    for contig, label in binning.items():
        if separator not in contig:
            raise ValueError(f"contig {contig!r} has no sample separator {separator!r}")
        parts[f"{contig.split(separator, 1)[0]}_{label}"].append(contig)
    return {
        contig: label
        for label, contigs in parts.items()
        if sum(lengths[c] for c in contigs) >= min_bp
        for contig in contigs
    }
