# Changelog

## 1.0.1 (2026-12-30)

One command from reads to depth, a live display, and one set of bin names. Binning itself is
unchanged: the same input gives the same bins as 1.0.0, now named by sample.

- Every bin in `bins.tsv` is one sample's and is named by it (`S1_bin_00012`,
  `S2_pooled_00007`), as the benchmark scores bins (D066). Before, the co-assembly step's bins
  shared one label across samples in `bins.tsv`. Bins under 200 kb are left out, and
  `run.json`'s `bins` counts the bins written.
- **Progress.** `cloverbin run` shows a live display on a terminal (every step, its bar, the
  networks' training, a rough time left) and plain dated lines elsewhere; both also go to
  `cloverbin.log` in the output folder. `--progress` chooses.
- **Result.** It ends with a readable summary in place of the statistics' JSON, which stay in
  `run.json`. `--json` prints a short JSON object for scripts and AI agents. Errors are one or two
  plain lines, with the traceback in the log, and missing input files are reported at once.
- **`cloverbin map`** (new): from the reads to the two depth tables in one command. It runs
  strobealign on every sample with the same live display, log, `--json` and exit codes as
  `cloverbin run`, and resumes after an interruption. It reports how much of each sample maps,
  and warns if little does or if two samples' files look swapped. An incomplete reads file is
  named as such. The depth is the same as from the steps by hand.
- **`cloverbin show`** (new): a finished run's summary again, with every bin, or the end of an
  unfinished run's log.
- `cloverbin run` counts the bins found so far, shows the groupings as they are made, and puts
  its progress in the window's title. Input files that do not go together are reported in the
  first step.
- The marker reference has a default folder, `~/cloverbin-refs`. `cloverbin contigs` and
  `cloverbin map` print the next command.
- `bin_info.tsv`: every bin's estimated quality, size and origin.
- Bin names are the same in every output file; `selection.tsv`, `pooled-selection.tsv`
  (`final_bins`) and `recruits.tsv` (`final_bin`) say what became of a bin or contig.
- `run.json`: `summary`, `status`, `command` and `diagnostics` are new; `samples` counts samples
  (depth columns moved to `depth_columns`); `binner_version` is now `cloverbin_version`.
- `cloverbin --help` answers at once. New dependency: `rich`.
- A logo: `docs/figures/logo.svg` (drawn by `docs/figures/make_logo.py`), shown in the README.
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
