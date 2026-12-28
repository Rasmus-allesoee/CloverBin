# State — 2026-12-28

Overwrite this file at the end of every session. Aim for about 60 lines, but
never drop useful, valid information to meet it (AGENTS.md).

**E078, the M3 milestone, is running (D063; `experiments/E078-m3-milestone/`).** Four Spot C3D
jobs (c3d-highmem-16, about $0.28/hour). Results so far (all in `results/runs.jsonl`):

| Dataset | v1 default (D062) | Others on the same contigs |
| --- | --- | --- |
| Airways (sealed, truth) | **163** NC, 185 at 2 kb, MQ 223, purity 0.948 (`20261228T035741Z-780544`) | E052: v0 125, SemiBin2 103, VAMB 81, MetaBAT2 60; published at 2 kb: TaxVAMB 238, COMEBin 145 |
| Urogenital (sealed, truth) | **152** NC, 163 at 2 kb, MQ 178, purity 0.966 (`20261227T234444Z-aa4f18`) | E052: v0 125, SemiBin2 113, VAMB 102, MetaBAT2 96; published at 2 kb: TaxVAMB 142–154, VAMB 124, COMEBin 116 |
| Six held-out people (CheckM2) | **223** NC, MQ 369, Q 286.8, 79 min (`20261228T063015Z-c8f3e6`) | SemiBin2 165 (152 min, `20261228T112628Z-0f88af`; pre-recluster 150), VAMB 119, MetaBAT2 52; ours ahead on every person |
| Marine GSA (truth) | **282** NC, 249 at 2 kb, MQ 341, purity 0.974, 380 min (`20261228T152942Z-61efc3`) | pre-encoder default 299 (purity 0.986, 205 min): a regression by the pre-written rule (> 3 NC, > 0.005 purity), a v1 limitation; SemiBin2 122 |

- *Job 4 in flight:* `20261228t215649z-e078-gi-cohort` (started 2026-12-28 21:57 UTC, budget
  ends about 09:40 UTC, GCP cap 09:57): GI halves done (the new mapping at -M 200 differs from
  GI's card depth, made at -M 100 in E060, in 17% of rows; the run uses the card depth like the
  190 reference), then `run:default:E078-gi`, then the cohort: checkm2db, aemb, TaxVAMB
  (`E078-cohort-taxvamb`), reads, `run:e078-taxonomy-reasm:E078-cohort-taxreasm`, `pre:` as
  `E078-cohort-tax`. A background waiter (`gcp.sh wait`) deletes its disk when it ends.
- *After job 4:* merge its run records from `gs://.../binner/runs/E078/runs/LABEL/run.jsonl`
  into `results/runs.jsonl`; write E078's Results and Verdict (GI before and after against 190;
  the taxonomy mode with reassembly against TaxVAMB and the default 325); lessons; STATE.
  Then the v1.0 release (README, license, tag, GitHub release, PyPI and Bioconda: approved).
- *Cost so far:* jobs 1–3 about $6.3 (22.8 VM-hours); job 4 about $2.7 more.
- *Lessons this milestone:* check job scripts with bash 5, not macOS bash 3.2 (an apostrophe in
  `${VAR:-...}` killed job 1's first try); `gzip | head -1` fails under pipefail (job 2's first
  try); the VM's account can create but not overwrite bucket objects (the Airways ledger line was
  rebuilt from its run record; per-step copies now go to `jobs/JOB/stepN/`).
- *COMEBin* is a free addendum (Kaggle or the owner's Mac from 2027-01-05).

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
