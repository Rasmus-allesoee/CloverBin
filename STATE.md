# State — 2026-12-28

Overwrite this file at the end of every session. Aim for about 60 lines, but
never drop useful, valid information to meet it (AGENTS.md).

**E078, the M3 milestone, is running (D063; `experiments/E078-m3-milestone/`).** A placement
benchmark of the default (D062), four Spot C3D jobs one after another (c3d-highmem-16, about
$0.30/hour, about $9 in all), each launched when the one before ends:
1. *Test sites* (Airways, Urogenital; `--milestone` from a clean commit), job
   `20261227t230400z-e078-test`, started 2026-12-27 23:04 UTC, cap 9 h. (The first try,
   `20261227t225416z-e078-test`, died in 2 minutes: bash 5 read an apostrophe in a parameter
   default as a quote; fixed in 7e200eb.)
2. *Six people:* `ds:prjna820119-megahit-n6 checkm2db run:default:E078-new6 split:prjna820119
   base:semibin2:E078-new6-semibin2 aemb:prjna820119 base:vamb:E078-new6-vamb
   base:metabat2:E078-new6-metabat2`, cap 10 h (budget 585).
3. *Marine GSA:* `ds:cami2-marine halves:marine run:default:E078-marine`, cap 14 h (825).
4. *GI, then the cohort* (only GI if jobs 1–3 cost over $7.5): `ds:cami2-gastrointestinal
   halves:gastrointestinal run:default:E078-gi ds:prjna820119-megahit checkm2db
   aemb:prjna820119 base:taxvamb:E078-cohort-taxvamb reads:prjna820119
   run:e078-taxonomy-reasm:E078-cohort-taxreasm pre:E078-cohort-taxreasm:E078-cohort-tax
   rmreads`, cap 12 h (705).
Launch each with `BINNER_VM=c3d scripts/gcp.sh run --spot --machine-type c3d-highmem-16
--disk-gb 300 --max-hours H --label e078-... -- bash experiments/E078-m3-milestone/vm-e078.sh
BUDGET STEPS`, one waiter (`gcp.sh wait`), pace checks at each step. Results land in
`gs://.../binner/runs/E078/runs/LABEL/run.jsonl`; merge them and the test ledger
(`runs/E078/jobs/JOB/test-ledger.jsonl`) into `results/` afterwards.
- *COMEBin* is a free addendum (Kaggle or the owner's Mac from 2027-01-05): a Spot T4 would cost
  $4–8 for the six people's 310,000 contigs over 1 kb.
- *New harness:* `binbench baseline --depth --taxonomy`, TaxVAMB as a tool,
  `configs/e078-taxonomy-reasm.yaml`.

**E077 is done (D061): reassembly is an option (recipe D: k 21,77 at 50x). D062: fragment views
joined the default** (MQ and Q up in every paired run, NC +2 cohort, +6 Oral real).

## Where we are

**M3 is open (plan.md, D031); its milestone (target 22) is the last step and is being redesigned.**
- E053–E069: selection, recruitment, the virtual co-assembly, real assemblies as a tier,
  references allowed, the genus split as `configs/taxonomy.yaml`.
- E070 (D050): on the real gut cohort SemiBin2 beat the old default 265 to 221.
- E071–E073 (D051–D055): our contrastive encoder: cohort 325 NC in 123 minutes.
- E074, E075 (D057, D058): cleaning dropped (no evidence separates look-alike contamination).
- E076 (D060): T-rec in the taxonomy mode. E077 (D061): reassembly as an option. D062: views.

**Configs.**
- **`configs/default.yaml` (D062):** v0 on `features: encoder` (`encoder_loss: ntxent`, two
  members pooled, 400 epochs, augmentation, `encoder_fragments: 4`); Leiden [1, 5, 10, 30, 50];
  the pooled pass; `recruit: learned`. Equal to `configs/e076-frag-s8.yaml` apart from seeds.
  Needs `--split-depth` (README).
- **`configs/taxonomy.yaml` (D049, D060, D062):** the default plus `taxonomy_split: genus` and
  `taxonomy_recruit: true` (a test keeps them equal otherwise). Needs a taxa file.
- `configs/e077-reasm-s20.yaml`: E077's validation: the D055 default, seed 20, reassembly with SPAdes' own rounds at 100x.

**Results** (NC; seed 8 unless noted; reference-assisted apart):

| Site | SemiBin2 | Default D055 | **Default D062** | Taxonomy mode (D060, on D055) |
| --- | ---: | ---: | ---: | ---: |
| Real gut cohort, 8 samples (CheckM2) | 265 | 323 (325 seed 0) | **325** (`20261224T232119Z-df8f67`) | 334 |
| Oral, real assembly (truth) | 41 | 70 (75 seed 0) | **76** (`20261225T025122Z-69dc1e`) | 79 |
| Six new people (CheckM2, seed 20) | not run | 213 | not run | not run |
| Test sites, gold-standard suite, marine | E052's | not run | milestone | milestone |

**Speed** (16 vCPUs, markers cached): cohort encoder 65 + binner 58 minutes (D062: 121.5 in
all); Oral real 30 + 26. SemiBin2 took 171 minutes on the cohort. Reassembly adds 103–160
minutes on the cohort (projected).

## Tools and data

- **E077 (`experiments/E077-reassembly/`):** `reasm77.py` and `plus77.py` (ceiling probes),
  `val77.py` and `sum77.py` (validation scoring and summaries), `sim77.py` (the pair-limit and
  skip-rule simulations), `kprobe77.py` (speed round 2: SPAdes recipes on the product's own read
  sets), `proj77.py` (stage-time projection: fit seconds to pairs, largest-first pool),
  `vm-e077.sh` and `vm-e077v.sh` (VM steps; `kprobe`). The probe's per-bin data is in
  `scratch/e077/kprobe/probe.json`.
- **E076 (`experiments/E076-recovery/`; `pixi run -e ml`):** `rec76.py` (recruiter ceilings),
  `enc76.py` (encoder trainings with fragment views, `--seed`), `chim76.py` (T-rec's arms),
  `prod76.py` (the product's recruiter on lib74 data), `score76.py`, `vm-e076.sh` (steps
  `run`, `runf`, `pre`, gates; caches encoder trainings in `binner/runs/E076/cache/`). The
  cohort card now lists its taxa file (Metabuli 1.2.0 + GTDB R226).
- **E075 (`experiments/E075-lookalike-evidence/`; `pixi run -e ml`):** `graph75.py` (each
  sample's MEGAHIT k141 graph from its final contigs, into `scratch/e075/graph-SITE.npz`),
  `evid75.py` (evidence added to E074's supervised test; `oral ARM T` exports bins),
  `mech75.py` (graph cleaning and completion), `sel75.py` (the selection's room), `near75.py`,
  `recheck75.py` (true-label and chimeric-contig ceilings).
  DIAMOND hit tables come from `binner/runs/E074/annot/`; MEGAHIT 1.2.10's osx-64 conda package
  provides `megahit_toolkit` (needs the default environment's `lib` on `DYLD_LIBRARY_PATH`).
- **E074 (`experiments/E074-gene-content-quality/`; run with `pixi run -e ml`, which holds
  lightgbm and h5py):** `annot74.py` and `vm-e074.sh` (genes and CheckM2's DIAMOND search once per
  dataset), `cm2.py` (`checkm2-counts`), `lib74.py` (a run's contigs, pieces, embedding, depth,
  gene content and truth, aligned; per-contig features relative to a bin), `reach74.py`,
  `clean74.py`, `diag74*.py`, `calls74.py`, `genus74.py` (genus or species labels of removed DNA),
  `export74.py` (pieces to a bins TSV for `binbench eval`). CheckM2 1.1.0's model files come from
  its GitHub release (tag 1.1.0, `checkm2/models` and `checkm2/data`) into `scratch/e074/`.
- **Bucket:** per-contig gene content for the cohort and Oral real (`binner/runs/E074/annot/`);
  E073's runs, bins, pools (`candidates.npz`) and embeddings (`binner/runs/E073/`); E072's encoder
  cache. Halves exist for the cohort, the probe, Oral real and marine real; the gold-standard and
  test cards have none yet.
- **Downloads to the Mac:** use `gcloud storage cat URL > file` for files over about 50 MB;
  `gcloud storage cp` stalls on this connection (sliced downloads).
- **Run log:** `results/runs.jsonl` (144 lines, 0.70 MB) plus closed parts
  `runs-2026-11.jsonl` and `runs-2026-12a.jsonl`; `binbench` reads them all. Close a new part
  before the active file passes 1 MB.

## Cloud

- **VMs, both TERMINATED, no job disks:** `dl-binner-cpu` (us-central1-a) and `dl-binner-c3d`
  (us-central1-f; C3D Spot). Two 30 GB boot disks remain. GPU quota: one T4 or L4 (Spot
  allowed); COMEBin has a CUDA environment (`scripts/gcp.sh run --gpu`).
- **Bucket:** about 504 GiB under `binner/` (reads 342 GiB, public mirrors of CAMI and SRA;
  runs 97 GiB; prepared datasets 61 GiB), about $11/month, plus boot disks $4.20/month.
- **Credits end 2027-01-12.** What is left covers the milestone (about $10) and storage only; no
  other VM spend. After that the trial ends and the bucket goes with it unless the owner
  upgrades: before then, choose which prepared datasets to copy to the owner's new Mac
  (downloads cost about $0.12/GB; the public reads can be fetched again from CAMI and ENA).
- **Free compute after the credits:** the owner's MacBook Pro (M5 Pro, 48 GB) from 2027-01-05,
  and Kaggle (30 GPU-hours a week; less stable).

## Next step: the M3 milestone as a placement benchmark (needs the owner's OK of the design)

The owner wants the milestone, the end of M3 and v1, to show where the binner stands among
today's tools. Proposal (E078), about $5–6 of the $10, leaving room for one rerun:
1. **Real, held out: the six new people** (`prjna820119-megahit-n6`; never used to design the
   binner), every tool on the same contigs and depth, CheckM2 1.1.0: our default, SemiBin2,
   COMEBin (GPU; needs sorted BAMs from the mirrored reads), VAMB, MetaBAT2, and GenomeFace if
   it installs. NC, MQ, Q, runtime and memory. One C3D job (about $3) and one Spot GPU job
   (about $2).
2. **CAMI II's sealed test sites** (Airways, Urogenital; truth), from a clean commit with
   `--milestone`: our default (halves' depth mapped first) against E052's SemiBin2, VAMB and
   MetaBAT2 on the same contigs; COMEBin, GenomeFace and TaxVAMB as published numbers, labelled.
3. **Dev results already measured** (cohort, Oral real), reported as dev. Cheap extras if money
   remains: VAMB and MetaBAT2 there, and TaxVAMB (VAMB 5.0.4) against our taxonomy mode with the
   same Metabuli labels on the cohort.
4. **Dropped from the old plan:** re-running the gold-standard dev suite and marine (both tiers):
   costly, and they show design sets or a non-human site rather than placement.
Then the v1.0 release: README (install, quick start, honest results and runtimes, limits),
license, version tag, GitHub release, PyPI and Bioconda (the owner approved publishing there,
2026-12-28). After it, on the new Mac (free): reassembly's real time, the depth-mapping reuse
check (E077's note), and further work.

> Start the M3 milestone in the binner repo: E078, a placement benchmark for v1 (plan.md target
> 22; D061, D062). By sending this prompt the owner approves the design in STATE.md and up to
> $8 of Spot VM time (C3D, plus one Spot T4 or L4 for COMEBin and GenomeFace). Downloads of
> public tools, databases, model weights and datasets need no OK. Read STATE.md, AGENTS.md,
> docs/benchmarks.md, D044–D062 in docs/decisions.md, E052's and E070's notes, and the cards of
> `prjna820119-megahit-n6`, `cami2-airways` and `cami2-urogenital`.
>
> 1. Write experiments/E078-... with the protocol before any run: tools, versions and their
>    documented settings; the same contigs, depth and evaluator for every tool; which numbers
>    are headline (NC), which secondary (MQ, Q, purity, runtime, memory); how published numbers
>    are labelled; and what a failed baseline run means (rerun once, else report it failed).
> 2. Preflight every VM step's inputs and time budget (memory: VM job preflight), then run the
>    CPU job and the GPU job, each self-stopping, with one waiter each and pace checks at every
>    stage boundary.
> 3. Open the test sites once, from a clean commit, with `--milestone`.
> 4. Write the results tables, the note, docs and STATE; commit, push; then prepare the v1.0
>    release (README, license, version, GitHub release, PyPI, Bioconda).
>
> Follow AGENTS.md's hard rules: sealed test data, truth never in `src/binner`, run ids for every
> number, Spot jobs that stop themselves, and ask before spending beyond the approval.
