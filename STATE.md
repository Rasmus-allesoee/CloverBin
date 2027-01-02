# State — 2027-01-02

Overwrite this file at the end of every session. Aim for about 60 lines, but
never drop useful, valid information to meet it (AGENTS.md).

**The goal is now a preprint (D069, D070): `docs/plan.md`, steps P0 to P8.**

**CloverBin v1.0.1 is released on GitHub, PyPI and Bioconda (D065–D068). M3 is closed (D064): v1 leads every binner we ran, on every human dataset** (`experiments/E078-m3-milestone/`; every number below is in `results/runs.jsonl`).

| Dataset | v1 default (D062) | Others on the same contigs |
| --- | --- | --- |
| Urogenital (sealed, truth) | **152** NC, 163 at 2 kb, purity 0.966 (`20261227T234444Z-aa4f18`) | E052: SemiBin2 113, VAMB 102, MetaBAT2 96; published at 2 kb: TaxVAMB 142–154, COMEBin 116 |
| Airways (sealed, truth) | **163** NC, 185 at 2 kb, purity 0.948 (`20261228T035741Z-780544`) | E052: SemiBin2 103, VAMB 81, MetaBAT2 60; published at 2 kb: TaxVAMB 238, COMEBin 145 |
| Six held-out people (CheckM2) | **223** NC, MQ 369, 79 min (`20261228T063015Z-c8f3e6`) | SemiBin2 165 (152 min), VAMB 119, MetaBAT2 52; ahead on every person |
| Marine GSA (truth) | **282** NC, purity 0.974, 380 min (`20261228T152942Z-61efc3`) | SemiBin2 122; pre-encoder default 299 (0.986, 205 min): a regression |
| GI GSA (truth) | **192** NC, purity 0.969 (`20261228T232424Z-a0af76`) | SemiBin2 153; pre-encoder default 190 (0.981): purity regression |
| Cohort, 8 people (CheckM2, dev) | 325 (E076); **taxonomy mode + reassembly 371** (`20261229T002759Z-6f5f89`), taxonomy mode 338 | SemiBin2 265 |

- *Limitations of v1 (by the rule written before the runs):* on CAMI's gold-standard contigs the
  encoder costs 0.012 purity (marine, GI) and 17 NC on marine; v1.1's first item.
- *Not measured:* TaxVAMB and COMEBin on real reads. TaxVAMB's CPU training projected to about 9
  hours on the cohort (145 s an epoch, 300 epochs); its job was stopped at 1.2 hours. Both need a
  GPU: a free addendum (Kaggle, or the owner's Mac from 2027-01-05).
- *Reassembly's stage time is measured:* 104 minutes on the cohort with D061's recipe (binner
  122), +33 NC in the taxonomy mode. It stays an option (D061, D064).
- *Cost:* seven jobs, 31.3 VM-hours on c3d-highmem-16 Spot, about $9.

## CloverBin 1.0.1 (D065–D068)

The owner named the tool **CloverBin** (Contrastive Learning, OVErlap-linked co-assembly,
Recruitment); licence MIT. Package and CLI `cloverbin` (`src/cloverbin`, `$CLOVERBIN_REFS`);
the harness stays in the repository (`pixi run binbench`, never shipped). Figures from the run
log: `docs/figures/make_figures.py --png`.

**Release status (2026-12-30):**
- *1.0.1:* tag `v1.0.1` on e590802, GitHub release with the wheel and sdist, and PyPI through the
  trusted publisher (release run 52649752971). It holds D066 (bins named by sample), D067 (live
  display, summary, `--json`) and D068 (`cloverbin map`, `cloverbin show`). The built wheel ran
  contigs, map, run and show on the mock data, and its bins are byte-identical to v1.0.0's;
  PyPI's package equals that wheel. Binning is unchanged, so E078's numbers hold for it.
- *To release:* set the version in `pyproject.toml`, `src/cloverbin/__init__.py` and
  `CITATION.cff` (a test checks they agree and that the changelog has it), push, wait for the
  checks, tag `vX.Y.Z`, then `gh release create`; publishing the release starts PyPI's workflow.
- *Repository:* `Rasmus-allesoee/CloverBin` (old links redirect); the local folder is still
  `binner`. PyPI has no recent PyTorch for Intel Macs, so `pip install` works on Linux and Apple
  Silicon only (the README says so).
- *Bioconda:* bioconda/bioconda-recipes#74122 was approved and merged on 2026-12-30, and 1.0.1 is
  on the channel. `conda create --dry-run` finds a solution for linux-64, osx-64 and osx-arm64; a
  full conda install has not been tried. For a new version, change the recipe's version, sha256
  and dependencies in a pull request, then comment `@BiocondaBot please add label`.
- *Known:* strobealign 0.20.0 crashes with `-U` and `-N` on a pair without any alignment record;
  `cloverbin map` does not use `-U`. *Not yet tried:* `pip install` on Apple Silicon
  (the pixi route works), `cloverbin map` with tens of samples, and a whole dataset of full-depth
  reads.
- *Mock data:* `scratch/mock` (local; two simulated samples, made by `make_mock.py`).
- *Logo (2026-12-30):* a hex sticker after the owner's sketch, `docs/figures/logo.svg`, with
  `logo.png` (README) and `social.png` (GitHub's social preview; only the owner can upload it, in
  the repository's Settings); `python3 docs/figures/make_logo.py --png` draws all three.
- *Author:* Rasmus Allesøe Nielsen, in CITATION.cff (family name "Allesøe Nielsen"), LICENSE and
  pyproject.toml.

## Configs

- **`configs/default.yaml` (D062):** v0 on `features: encoder` (NT-Xent, two members pooled,
  400 epochs, augmentation, `encoder_fragments: 4`); Leiden [1, 5, 10, 30, 50]; the pooled pass;
  `recruit: learned`. Needs split depth (`cloverbin depth sample --halves`).
- **`configs/taxonomy.yaml`:** the default plus `taxonomy_split: genus`, `taxonomy_recruit: true`;
  needs a taxa file (Metabuli + GTDB R226). `configs/e078-taxonomy-reasm.yaml` adds
  `reassemble: own`.

## Tools and data

- **E078:** `experiments/E078-m3-milestone/vm-e078.sh` (steps `ds`, `halves`, `aemb`, `split`,
  `checkm2db`, `run`, `base`, `reads`, `rmreads`, `pre`; every result to
  `gs://.../binner/runs/E078/`). `binbench baseline --tool taxvamb --taxonomy FILE` exists.
- **Earlier experiments' tools** (E074–E077) are listed in their notes.
- **Run log:** `results/runs.jsonl` (155 lines, 0.82 MB) plus closed parts `runs-2026-11.jsonl`
  and `runs-2026-12a.jsonl`; close a new part before the active file passes 1 MB.
- **Downloads to the Mac:** `gcloud storage cat URL > file` for files over about 50 MB.

## The owner's Mac (since 2026-12-31)

- **Apple M5 Pro** (arm64, 15 cores, 48 GB, about 700 GB free); it replaced the Intel Mac. The
  default pixi environment was built with `pixi install --locked`; `pixi.lock` is unchanged. All
  326 tests pass (3 skipped, they need the prep environment). `data/`, `runs/` and `scratch/`
  came over intact, and the GitHub and Google Cloud logins work.
- **Same bins without the encoder:** `configs/e053.yaml` on the three MAM datasets gives the bins
  of `20261204T130213Z-4ba9f1`, `20261204T130303Z-3fe28e` and `20261204T130830Z-a975c0` exactly.
- **Not the same bins with the encoder:** Apple Silicon has no MKL build of PyTorch, so the same
  seed trains slightly different networks. On the mock data (8 genomes, seed 0) the Intel Mac
  recovered 8 NC and the M5 6; seven other seeds on the M5 gave 6 to 8. The M5 repeats itself
  exactly, at any thread count. *Not yet checked:* the default config on a real benchmark there.
  Until then, do not mix M5 and VM encoder runs in one comparison.
- **Missing on it:** Rust (the tools built in `scratch/E058` to `scratch/E065` are Intel-only;
  their sources are in `experiments/`) and Rosetta.

## Cloud

- **VMs:** `dl-binner-cpu` and `dl-binner-c3d`, both TERMINATED; two 30 GB boot disks
  ($4.20/month). No job disks.
- **Bucket:** about 504 GiB under `binner/` (public read mirrors 342 GiB, runs about 97 GiB,
  prepared datasets 61 GiB), about $11/month.
- **Credits end 2027-01-12** and now cover storage only: no more VM spend without the owner.
  What we need from the bucket is now on the owner's Mac (P0 below). Deleting the bucket or anything
  in it needs the owner's OK.

## Next step: the road to a preprint (D069 to D072)

`docs/plan.md` holds the roadmap, P0 to P8, with what the paper can claim today and what is
missing. P0 is under way.

1. **P0, before 2027-01-12: the first copy is done and checked (2027-01-02).** `data/gcs-archive/`
   mirrors the bucket's paths: 5,670 files, 111 GB, and every one matches Google's checksum
   (`scratch/p0/verify.py`; the list is `data/gcs-archive/MD5SUMS`). **Left: the second copy** on the
   owner's external disk (110 GB free), with `scratch/p0/second-copy.sh "/Volumes/<disk>/cloverbin-archive"`:
   about 104 GB, without CheckM2's public database and E057's per-read tables. Then ask the owner
   about deleting the bucket and the two boot disks. About 97 of January's 100 free GB are used.
2. **Oracle's free trial (D071, D072):** about 20 days of upgrades (P4), then the paper's runs (P6),
   adjusted as we go. **Do not open it yet:** its 30 days start at sign-up. First finish P0, P1, P2a
   and a ranked list of upgrade ideas (plan.md, "Compute"); the sign-up checklist is in cloud.md.
   *The owner, any time:* write to the former co-supervisor at SDU about reading or co-authoring
   and an arXiv endorsement, and ask bioRxiv whether an independent researcher may submit.
3. **Then P1 and P2a:** the M5 as a benchmark machine (the default on `cami2-oral-megahit`, CheckM2
   and SemiBin2 on the Mac), and the audit. Known findings for P2: the README says the sealed
   sites were "scored once, at the end", but they were opened twice (E052, E078); the encoder
   loads checkpoints with `torch.load(weights_only=False)`; 28 tracked files name the bucket.

**Decided on 2027-01-01 (D070):** the agent drafts the paper and the owner directs and reviews; a
short full paper of about 3,000 words; no job longer than one night on the Mac.

**Seed spread (corrected 2027-01-01):** D055's configuration gave 325, 323 and 315 NC on the cohort
and 75, 70 and 71 on Oral real (seeds 0, 8, 20). Use at least three seeds for any gain under
about 10 NC; E076 to E078 assumed a spread of 2–3.

> Continue in the CloverBin repo. Read AGENTS.md, STATE.md and docs/plan.md. Finish P0: when the
> owner has plugged in the external disk, make and check the second copy with
> `scratch/p0/second-copy.sh`. Download nothing more from the bucket this month, delete nothing
> without the owner's OK, and start no VM. Then P1: tell the owner the time and load first.
