# CloverBin <img src="https://raw.githubusercontent.com/Rasmus-allesoee/CloverBin/main/docs/figures/logo.png" align="right" height="160" alt="CloverBin logo">

**Metagenomic genome binning with contrastive learning, overlap-linked co-assembly and
recruitment.**

[![checks](https://github.com/Rasmus-allesoee/CloverBin/actions/workflows/ci.yml/badge.svg)](https://github.com/Rasmus-allesoee/CloverBin/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/cloverbin)](https://pypi.org/project/cloverbin/)
[![Bioconda](https://img.shields.io/conda/vn/bioconda/cloverbin?label=bioconda)](https://anaconda.org/bioconda/cloverbin)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/Rasmus-allesoee/CloverBin/blob/main/LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)

CloverBin sorts the contigs of metagenome assemblies into genomes (metagenome-assembled
genomes, MAGs). It is built for multi-sample studies of human-associated microbiomes, works on
other habitats, and runs on a CPU.

- **More genomes on real data.** On six people from a public human-gut cohort that were never
  used to develop it, CloverBin recovered **223 near-complete genomes, against SemiBin2's 165**
  (+35%), VAMB's 119 and MetaBAT2's 52, and it was ahead for every one of the six people.
- **Confirmed on sealed test data.** On the two CAMI II sites we held back until the end
  (Urogenital and Airways, scored against the true genomes), it recovered **152 and 163**
  near-complete genomes, against SemiBin2's 113 and 103.
- **Faster and lighter than SemiBin2.** About half SemiBin2's runtime and memory on the same
  machine (79 against 152 minutes, 10 against 23 GB, 16 vCPUs).
- **Two optional boosts.** A reference-assisted taxonomy mode and per-bin reassembly take the
  development cohort from 325 to 371 near-complete genomes.

Every number on this page comes from a logged run in this repository
([how we benchmark](#benchmarks)).

**Contents:** [How it works](#how-it-works) · [Benchmarks](#benchmarks) ·
[Installation](#installation) · [Quick start](#quick-start) · [Options](#options) ·
[Output](#output) · [Limitations](#limitations) · [Citation](#citation) ·
[Development](#development)

## How it works

![How CloverBin works: inputs, preparation, the six steps of cloverbin run, options and output](https://raw.githubusercontent.com/Rasmus-allesoee/CloverBin/main/docs/figures/architecture.png)

CloverBin takes one assembly per sample and every sample's reads. Each sample keeps its own
bins, while the other samples contribute their read depth and their overlapping contigs.

1. **Contrastive learning.** For each sample, two small neural networks learn an embedding of
   its contigs from 4-mer composition and the read depth of each contig's two halves, across
   all samples. They are trained on the sample's own contigs, with no reference: two views of
   the same contig (the whole contig, one of its halves or a short fragment, with noise added
   to the depth) are pulled together, and the other contigs in the batch pushed apart (NT-Xent
   loss, as in COMEBin).
2. **Marker genes.** Genes are called with pyrodigal and 107 single-copy marker genes are
   found with pyhmmer, to score any group of contigs for completeness and contamination.
3. **Candidate bins.** A k-nearest-neighbour graph of the embedding is clustered with Leiden at
   many resolutions and edge cut-offs, for each sample and network, giving a large pool of
   overlapping candidate bins.
4. **Selection.** A DAS Tool-style score picks the best non-overlapping bins from the pool by
   their marker genes.
5. **Recruitment.** A classifier trained on the run's own bins assigns contigs the bins left
   out, including short ones down to 500 bp, and joins split-off pieces of the same genome.
   A statistical test guards against false additions.
6. **Overlap-linked co-assembly.** Contigs from different samples that overlap are joined into
   longer pieces (tolerating the small differences real assemblies have), and the pieces are
   binned again. Where a genome is fragmented or shallow in one sample, a longer overlapping
   contig from another sample shows which of that sample's contigs belong together. Each
   sample then keeps whichever version of the genome, its own bin or the co-assembly one, has
   the better marker-gene quality. Other samples only provide evidence: **every bin holds
   contigs from one sample's own assembly.**

The name spells the method: **C**ontrastive **L**earning, **OVE**rlap-linked co-assembly and
**R**ecruitment.

## Benchmarks

All tools got the same contigs and the same read depth. Near-complete (NC) means a genome
recovered by a bin more than 90% complete and less than 5% contaminated; medium quality (MQ)
means more than 50% and less than 10%. Real samples are scored with CheckM2; the simulated CAMI
II sites are scored against their known genomes. Baselines ran with their documented
recommended settings.

![Near-complete genomes recovered by CloverBin, SemiBin2, VAMB and MetaBAT2 on six held-out people and four CAMI II sites](https://raw.githubusercontent.com/Rasmus-allesoee/CloverBin/main/docs/figures/recovery.png)

- **Six held-out people** (real reads): six people of Han et al. 2025's Human gut II cohort
  (PRJNA820119), assembled per sample with MEGAHIT, kept out of all development.
- **Urogenital and Airways** are CAMI II test sites, sealed during development and scored
  once, at the end. **Gastrointestinal** and **Marine** were used during development.

![Near-complete and medium-quality bins on the six held-out people](https://raw.githubusercontent.com/Rasmus-allesoee/CloverBin/main/docs/figures/quality.png)

The lead holds beyond the near-complete line: CloverBin also has the most medium-quality bins,
so its extra near-complete genomes are not bins pushed over a threshold at others' expense.

![Binning time and peak memory on the six held-out people](https://raw.githubusercontent.com/Rasmus-allesoee/CloverBin/main/docs/figures/runtime.png)

![CloverBin's default, taxonomy mode and reassembly on the development cohort](https://raw.githubusercontent.com/Rasmus-allesoee/CloverBin/main/docs/figures/modes.png)

**Published numbers** (other evaluation runs, so only roughly comparable): on the same two
sealed CAMI II sites with contigs of at least 2 kb, Kutuzova et al. 2026 (TaxVAMB, *Nature
Biotechnology*) report:

| NC genomes, contigs ≥ 2 kb | CloverBin (ours) | TaxVAMB | COMEBin | VAMB | MetaBAT2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| CAMI II Urogenital | **163** | 142–154 | 116 | 124 | 71 |
| CAMI II Airways | 185 | **238** | 145 | | |

TaxVAMB uses reference taxonomy, so its fair rival is CloverBin's taxonomy mode, which we have
not yet run on these sites. COMEBin and TaxVAMB need a GPU and have not yet been run on the
real cohorts; that comparison is planned.

Every run behind these figures, with its run id, configuration and commit, is in
[`experiments/E078-m3-milestone`](https://github.com/Rasmus-allesoee/CloverBin/blob/main/experiments/E078-m3-milestone/README.md)
and [`results/runs.jsonl`](https://github.com/Rasmus-allesoee/CloverBin/blob/main/results/runs.jsonl).
The figures are drawn from that log by
[`docs/figures/make_figures.py`](https://github.com/Rasmus-allesoee/CloverBin/blob/main/docs/figures/make_figures.py).

## Installation

CloverBin needs Python 3.11 or newer and runs on Linux and macOS (CPU only). Besides the Python
package you need [strobealign](https://github.com/ksahlin/strobealign) to map reads; the
options also use minimap2, SPAdes and Metabuli.

**Conda (Bioconda).** The simplest route, which also installs strobealign, minimap2 and SPAdes
(Linux, Intel and Apple Silicon Macs):

```bash
conda create -n cloverbin -c conda-forge -c bioconda cloverbin
conda activate cloverbin
```

**pip (PyPI).** Installs CloverBin and its Python libraries (including PyTorch for CPU); install
strobealign separately, for example with `conda install -c bioconda strobealign`. PyPI has no
recent PyTorch for Intel Macs, so on an Intel Mac use conda or pixi.

```bash
pip install cloverbin
```

**From source (pixi).** The exact environment we develop and benchmark in, from `pixi.lock`
(Linux, Intel and Apple Silicon Macs):

```bash
git clone https://github.com/Rasmus-allesoee/CloverBin.git
cd CloverBin
pixi install
pixi run cloverbin --help
```

Then download the marker gene profiles once (16 MB, checked against their SHA-256; they go to
`~/cloverbin-refs` unless `--refs` or `$CLOVERBIN_REFS` names another folder):

```bash
cloverbin refs
```

## Quick start

You need one assembly per sample (for example from MEGAHIT or metaSPAdes) and each sample's
reads. The example has three samples, `S1`, `S2` and `S3`, with paired reads. Each command
prints the next one.

**1. Join the assemblies** into one FASTA whose contig ids start with the sample name and the
separator `C` (`S1C...`). Sample names must not contain the separator.

```bash
cloverbin contigs --out contigs.fna S1=S1.contigs.fa S2=S2.contigs.fa S3=S3.contigs.fa
```

**2. Map every sample's reads** to all contigs with strobealign and compute their depth.
(It needs version 1.0.1 or newer; you can also take the [steps by hand](#mapping-by-hand).)

```bash
cloverbin map --contigs contigs.fna --separator C --threads 16 --out mapped \
  S1=reads/S1_R1.fq.gz,reads/S1_R2.fq.gz \
  S2=reads/S2_R1.fq.gz,reads/S2_R2.fq.gz \
  S3=reads/S3_R1.fq.gz,reads/S3_R2.fq.gz
```

For many samples, `--reads reads.tsv` takes a table instead: one line per sample, tab-separated,
`sample`, `reads_1`, `reads_2`. If the command is interrupted, repeat it: finished samples are
kept. It ends with how much of each sample maps, and warns if little does or if the files of two
samples look swapped.

**3. Bin.**

```bash
cloverbin run --contigs contigs.fna --depth mapped/depth.tsv.gz \
  --split-depth mapped/halves.tsv.gz --separator C --threads 16 --out out
```

Both commands show every step live, and a rough time left:

![The live display of cloverbin map and cloverbin run on a small simulated dataset](https://raw.githubusercontent.com/Rasmus-allesoee/CloverBin/main/docs/figures/terminal.png)

- **Mapping:** a row for each sample's reads and a group of blocks for each sample's contigs. A
  block rises as the reads land on that part of the contigs, so you can see which samples share
  genomes.
- **Binning:** the networks filling up as they train, the ways the contigs were grouped, and the
  bins found so far, by estimated quality.

It ends with a summary: the bins and their estimated quality, in total and per sample, and
where the files are. `cloverbin show out` prints it again later, with every bin.

**4. Check the bins**, for example with CheckM2:

```bash
checkm2 predict --input out/bins --extension fa --output-directory out/checkm2 --threads 16
```

A single sample works too: join one assembly in step 1. With one sample the co-assembly step
has nothing to join and depth cannot be compared across samples, so expect fewer genomes.

### Mapping by hand

`cloverbin map` runs the steps below. Run them yourself to spread the samples over the jobs of a
cluster, or to change strobealign's options. `-N -1 --st 1.0 -M 200` keeps every equally good
placement of a read, which `cloverbin depth sample` shares out between contigs; `--halves` also
writes each contig half's depth for the encoder. Set `-r` to your read length.

```bash
strobealign -t 16 -i -r 150 contigs.fna
mkdir -p depth
for s in S1 S2 S3; do
  strobealign -t 16 --use-index -r 150 -N -1 --st 1.0 -M 200 contigs.fna \
      reads/${s}_R1.fq.gz reads/${s}_R2.fq.gz \
    | cloverbin depth sample --name $s --separator C --halves --out-prefix depth/$s --threads 4
done
cloverbin depth merge --out depth.tsv.gz depth/*.depth.tsv.gz
cloverbin depth merge --halves --out halves.tsv.gz depth/*.halves.tsv.gz
```

## Options

**Taxonomy mode** (`--config taxonomy`, reference-assisted). Labels from
[Metabuli](https://github.com/steineggerlab/Metabuli) with its GTDB database (release 226; a
large download) add species candidates, split bins that mix genera, and recruit contigs by
label. It added 13 near-complete genomes on the development cohort.

```bash
metabuli classify --seq-mode 3 --lineage 1 --match-per-kmer 8 --threads 16 \
  contigs.fna gtdb226/ metabuli job
cloverbin taxa --metabuli metabuli/job_classifications.tsv --out taxa.tsv
cloverbin run ... --config taxonomy --taxonomy taxa.tsv
```

**Reassembly** (`--reassemble`). After binning, SPAdes rebuilds each bin from its own sample's
reads, and the rebuilt bin replaces the original when our marker genes score it at least as
well. It added 33 near-complete
genomes on the development cohort and nearly doubles the runtime. It needs the reads table that
`cloverbin map` writes.

```bash
cloverbin run ... --reassemble --reads mapped/reads.tsv
```

**Your own configuration.** `--config FILE` takes a YAML file; start from
[`configs/default.yaml`](https://github.com/Rasmus-allesoee/CloverBin/blob/main/configs/default.yaml),
whose comments explain each setting. Unknown keys are an error.

## Output

In the `--out` folder:

| File | Contents |
| --- | --- |
| `bins/<sample>_<bin>.fa` | one FASTA per bin, ready for CheckM2 or GTDB-Tk |
| `bin_info.tsv` | one line per bin, best first: estimated completeness and contamination, quality tier, size, contigs, N50, origin |
| `bins.tsv` | `contig_id`, `bin_id` for every binned contig |
| `run.json` | the full record: a summary, version, command, configuration, input checksums, counts, stage timings and peak memory |
| `cloverbin.log` | every step with its time and result, and the traceback if a run failed |

The quality in `bin_info.tsv` is CloverBin's own estimate from its 107 marker genes; check it
with CheckM2 before you report it. The other files explain how the bins came about:

| File | Contents |
| --- | --- |
| `selection.tsv` | the bins chosen per sample before the co-assembly step; `final_bins` names what each became (empty: replaced) |
| `recruits.tsv` | contigs added by recruitment, to which bin, and `final_bin`, where they ended |
| `pooled.tsv`, `pooled-selection.tsv` | the co-assembly step's bins and which per-sample bins they replaced |
| `reassembled.fna`, `reassemble.json` | with `--reassemble`: rebuilt contigs and each bin's choice |

Every bin is one sample's, and its name starts with that sample (`S1_bin_00012`,
`S2_pooled_00007`). A bin named `pooled` comes from the co-assembly step; the same number in
two samples means the same genome was found in both, each bin holding its own sample's contigs.
Bins under 200 kb are not written. `--no-fasta` writes `bins.tsv` without the FASTA files.

### For scripts and AI agents

- `cloverbin run ... --json` prints one short JSON object on stdout: `status`, the number of
  bins, their quality, per-sample counts, notes, the output files and the next command. A
  failed run prints `status: "failed"` with the `step`, the `error` and the `log`.
  `cloverbin map ... --json` does the same for the mapping.
- `cloverbin show FOLDER --json` prints that object again later, for any output folder of
  `cloverbin run` or `cloverbin map`. If the run failed or has not finished, it prints the error
  or the last lines of the log instead, and the exit code is 1.
- Exit codes: 0 finished, 1 failed, 2 wrong options, 130 interrupted. `run.json` (or `map.json`)
  is written last, with `"status": "complete"`.
- Files that do not go together (another assembly's depth table, a wrong separator, a sample
  without reads) stop a run in its first step, not after an hour.
- Without a terminal, progress is plain dated lines on stderr, a few per step
  (`--progress live|plain|off` chooses). The same lines are in `cloverbin.log`.
- For the result read `summary` in `run.json` or `bin_info.tsv`; bin names are the same in every
  file. `run.json` also describes the diagnostic files, under `diagnostics`.

## Limitations

- **Simulated gold-standard contigs.** On CAMI II's error-free contigs the learned encoder
  costs a little purity (0.012 on Marine and Gastrointestinal) and, on Marine, 17 near-complete
  genomes against our earlier, encoder-free version. On real reads the encoder is the source of
  the lead. Improving this is the first item for v1.1.
- **Not yet compared:** COMEBin and TaxVAMB on real reads (both need a GPU).
- **Large datasets take time.** Marine (10 samples, 18 million contigs) took 380 minutes on 16
  vCPUs; the encoder is about a third of that.
- **Tuned on human gut.** Development used human-associated data; Marine is the only
  non-human site tested.
- **Reference-assisted mode.** Metabuli's GTDB database shares genomes with the CAMI
  benchmarks, so taxonomy-mode results on CAMI would be optimistic; the default uses no
  reference genomes.

## Citation

A paper is in preparation. Until then, please cite this repository
([`CITATION.cff`](https://github.com/Rasmus-allesoee/CloverBin/blob/main/CITATION.cff)) and the
tools CloverBin builds on.

CloverBin's marker gene profiles are SemiBin2's 107-marker set (originally from Pfam and
TIGRFAM), downloaded from the SemiBin repository at a pinned commit. It uses pyrodigal, pyhmmer,
PyTorch, igraph and leidenalg, and follows ideas from COMEBin (contrastive learning), DAS Tool
(bin selection) and SemiBin2.

## Development

This repository is also CloverBin's open research record:

| Path | Contents |
| --- | --- |
| `src/cloverbin/` | the binner (never sees benchmark truth; a test enforces it) |
| `src/binbench/` | the benchmark harness: datasets, truth, metrics, run log, sealed test sets (`pixi run binbench`) |
| `configs/` | configurations; `default.yaml` is the released one |
| `experiments/` | one note per experiment, including negative results |
| `results/` | the run log behind every reported number, and the test-set access ledger |
| `docs/` | intent, lessons, plan, benchmark protocol, architecture, decisions |

```bash
pixi run check     # lint and tests
pixi run binbench --help
```

How coding agents work here: [AGENTS.md](https://github.com/Rasmus-allesoee/CloverBin/blob/main/AGENTS.md).
The project continues [dl_binner](https://github.com/Rasmus-allesoee/dl_binner).

## License

MIT, see [LICENSE](https://github.com/Rasmus-allesoee/CloverBin/blob/main/LICENSE).
