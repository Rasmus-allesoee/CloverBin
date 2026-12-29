"""Per-contig feature extraction (composition and abundance)."""

from cloverbin.features.abundance import abundance_features
from cloverbin.features.composition import (
    canonical_index,
    kmer_count_matrix,
    kmer_counts,
    kmer_frequencies,
)

__all__ = [
    "abundance_features",
    "canonical_index",
    "kmer_count_matrix",
    "kmer_counts",
    "kmer_frequencies",
]
