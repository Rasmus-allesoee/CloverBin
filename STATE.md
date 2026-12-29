# State — 2026-12-29

Overwrite this file at the end of every session. Aim for about 60 lines, but
never drop useful, valid information to meet it (AGENTS.md).

**M3 is closed (D064). E078, the milestone, is done: v1 leads every binner we ran, on every
human dataset** (`experiments/E078-m3-milestone/`; every number below is in `results/runs.jsonl`).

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

## v1.0 release: branch `release-v1` (pushed; not merged)

Done there: Apple Silicon environments (osx-arm64; PyTorch 2.13 `cpu_generic`); `binner refs`
downloads the marker HMMs (pinned SemiBin commit); the package declares its libraries for pip;
presets (`binner run` uses the default config unless `--config` names a file or `taxonomy`;
`--reassemble` switches on reassembly); `binner contigs` joins per-sample assemblies. Checks pass
(263 passed). Main's 7d69355 and the E078 write-up still need merging into it.

**Waiting on the owner:**
- *The package name:* `binner` is taken on PyPI by an unrelated package (Bioconda and
  conda-forge are free).
- *The license:* MIT (as SemiBin2 and VAMB) recommended; GPL-3.0 the alternative (pyrodigal and
  leidenalg are GPL-3.0 libraries we import; SPAdes is an external program).

**Then:** rename if needed, LICENSE, version 1.0.0, README (install with pixi, pip and Bioconda;
quick start: `binner contigs` → strobealign → `binner depth sample --halves` → `binner depth
merge` → `binner refs` → `binner run`; E078's results; runtimes; limitations; marker HMM
attribution: SemiBin, Pfam, TIGRFAM), tag, GitHub release, PyPI, a Bioconda recipe. PyPI and
Bioconda are approved (2026-12-28). Test the quick start end to end on real reads, ideally on
the owner's Apple Silicon Mac after 2027-01-05.

## Configs

- **`configs/default.yaml` (D062):** v0 on `features: encoder` (NT-Xent, two members pooled,
  400 epochs, augmentation, `encoder_fragments: 4`); Leiden [1, 5, 10, 30, 50]; the pooled pass;
  `recruit: learned`. Needs split depth (`binner depth sample --halves`).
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

## Next step: the v1.0 release

1. Get the owner's answers on the name and the license.
2. Merge `main` into `release-v1`; apply the name, LICENSE and version; write the README.
3. `pixi run check`; build the wheel and sdist; tag `v1.0.0`; GitHub release; PyPI; Bioconda
   recipe (a pull request to bioconda-recipes).
4. Before 2027-01-12: the bucket copy decision.
5. After 2027-01-05, free: the quick start on the owner's Mac; COMEBin and TaxVAMB on the six
   people (Kaggle GPU) as E078's addendum; v1.1 (the encoder's purity on gold-standard contigs).

> Continue in the binner repo: prepare the v1.0 release on branch `release-v1`. Read STATE.md,
> AGENTS.md, D064 and `experiments/E078-m3-milestone/README.md`. Merge main into release-v1,
> apply the owner's package name and license, write the README from E078's results, run the
> checks, then tag v1.0.0 and publish (GitHub release, PyPI, Bioconda: approved). Follow
> AGENTS.md's hard rules; no VM spend.
