# Changelog

## Unreleased (1.0.1)

- Every bin in `bins.tsv` is one sample's and is named by it (`S1_bin_00012`,
  `S2_pooled_00007`), as the benchmark scores bins (D066). Before, the co-assembly step's bins
  shared one label across samples in `bins.tsv`. Bins under 200 kb are left out, and
  `run.json`'s `bins` counts the bins written.
- The repository moved to `Rasmus-allesoee/CloverBin`; the author's full name is in the
  package metadata.

## 1.0.0 (2026-12-29)

The first public release (decisions D062–D065 in `docs/decisions.md`).

- **Binning (the default):** contrastive encoders per sample (NT-Xent, two networks, 4-mers and
  split depth, augmented views), marker genes, kNN graphs with a Leiden grid, DAS Tool-style
  selection, learned recruitment, and the overlap-linked co-assembly pass.
- **Options:** the taxonomy mode (`--config taxonomy`, Metabuli + GTDB labels) and per-bin
  reassembly (`--reassemble`, SPAdes).
- **Commands:** `cloverbin contigs`, `cloverbin depth sample|merge`, `cloverbin refs`,
  `cloverbin taxa` and `cloverbin run`, which writes one FASTA per bin.
- **Benchmark (E078):** 223 near-complete genomes on six held-out people (SemiBin2 165), 152 and
  163 on the sealed CAMI II Urogenital and Airways sites (SemiBin2 113 and 103).
- **Known limitations:** a small purity cost on CAMI II gold-standard contigs (Marine,
  Gastrointestinal); COMEBin and TaxVAMB not yet compared on real reads.
