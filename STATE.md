# State — 2026-12-30

Overwrite this file at the end of every session. Aim for about 60 lines, but
never drop useful, valid information to meet it (AGENTS.md).

**CloverBin v1.0.1 is released on GitHub and PyPI (D065–D068); Bioconda is under review. M3 is closed (D064): v1 leads every binner we ran, on every human dataset** (`experiments/E078-m3-milestone/`; every number below is in `results/runs.jsonl`).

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
- *Bioconda:* bioconda/bioconda-recipes#74122 (fork `Rasmus-allesoee/bioconda-recipes`, branch
  `add-cloverbin`), moved to 1.0.1 on 2026-12-30 (commit 4a37151: version, the tag archive's
  sha256 `b65190b8…1ca2`, `rich >=13.7`); its checks were running then. **It is not yet in the
  reviewers' queue:** once the checks pass, the comment `@BiocondaBot please add label` asks for a
  review (their pull request template), and it has never been posted. It needs the owner's OK.
- *Known:* strobealign 0.20.0 crashes with `-U` and `-N` on a pair without any alignment record;
  `cloverbin map` does not use `-U`. *Not yet tried:* the quick start on Apple Silicon,
  `cloverbin map` with tens of samples, and a whole dataset of full-depth reads.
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

## Cloud

- **VMs:** `dl-binner-cpu` and `dl-binner-c3d`, both TERMINATED; two 30 GB boot disks
  ($4.20/month). No job disks.
- **Bucket:** about 504 GiB under `binner/` (public read mirrors 342 GiB, runs about 97 GiB,
  prepared datasets 61 GiB), about $11/month.
- **Credits end 2027-01-12** and now cover storage only: no more VM spend without the owner.
  Before then, choose which prepared datasets to copy to the owner's Mac (about $0.12/GB);
  deleting the public read mirrors (fetchable again from CAMI and ENA) needs the owner's OK.

## Next step: finish publishing, then the new Mac

1. Bioconda #74122: when its checks pass, ask for the review label (above, owner's OK); fix what
   its reviewers ask; after the merge, update the README
   (install line, PyPI and Bioconda badges); PyPI shows the new README from the next release.
2. Before 2027-01-12: the credits cover storage only (about $6.5 of bucket and boot disks to
   then); decide which prepared datasets to copy to the owner's Mac (about $0.12/GB egress)
   and whether to delete the public read mirrors (342 GiB, fetchable again; owner's OK).
3. From 2026-12-30, free, on the owner's new Mac (M5 Pro, 48 GB) and Kaggle: the quick start on
   real reads with pixi and pip on Apple Silicon; COMEBin and TaxVAMB on the six people (E078's
   addendum); then v1.1 (the encoder's purity on gold-standard contigs). To test as part of
   the next experiment, not yet decided: strain purity on real data (polymorphic sites per
   bin, CloverBin against SemiBin2, pooled pass on and off; `docs/plan.md`, M4 and later).

> Continue in the CloverBin repo. Read STATE.md and AGENTS.md. Check the Bioconda pull request
> #74122 and answer its CI or reviewers; after it merges, update the README's install section
> and badges. Then, on the owner's new Apple Silicon Mac, run the README's quick start end to
> end on a real sample pair (pixi and pip) and record the runtime. No VM spend.
