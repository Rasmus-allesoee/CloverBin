# E078 — The M3 milestone: where v1 stands among today's binners

Status: done (2026-12-29) · Verdict: keep (v1 is the D062 default) · Datasets: cami2-airways, cami2-urogenital (test,
sealed), prjna820119-megahit-n6, cami2-marine, cami2-gastrointestinal, prjna820119-megahit

## Question

M3 and v1 end here. Where does the released default (`configs/default.yaml`, D062: the
contrastive encoder with short-fragment views) stand against SemiBin2, VAMB, MetaBAT2, TaxVAMB
and COMEBin? Measured where nothing was tuned: the sealed CAMI II test sites and six real people
the default never saw. Also: did the encoder (E071–E073), judged only on real data, cost
anything on gold-standard contigs (D055's and D062's revisit triggers)?

The owner shaped the design (2026-12-28, D063): two sealed human sites rather than all five,
marine for a non-human environment, the six held-out people as the real-data headline, the
8-person cohort reported as development data, GenomeFace not run (abandoned), and the taxonomy
mode with reassembly as the tool's strongest setting.

## Plan (written 2026-12-28, before any run)

One run of each tool, seed 0 for ours (the shipped default). Run-to-run spread is 2–3 NC.

| Part | Dataset | Runs | Compared with |
| --- | --- | --- | --- |
| A | Airways, Urogenital (test, truth, `--milestone`) | our default; each sample's reads mapped first (`binner depth --halves`: the card's `sam` depth and the encoder's halves) | E052's SemiBin2, VAMB, MetaBAT2 on the same contigs and evaluator; E052's v0 (M2); published TaxVAMB 2026 numbers at ≥ 2 kb (TaxVAMB, COMEBin, VAMB, MetaBAT2), labelled |
| B | Six people, `prjna820119-megahit-n6` (CheckM2 1.1.0) | our default; SemiBin2 2.6.1 (`multi_easy_bin` steps, strobealign-aemb split depth, its documented route); VAMB 5.0.4 and MetaBAT2 2.18 (strobealign `--aemb` whole-contig depth, as E052) | each other |
| C | Marine GSA (truth) | our default (halves mapped first) | the pre-encoder default (299 NC, E065/E069), E064's SemiBin2 (122); CompleteBin 2026's published marine results, labelled |
| D1 | Gastrointestinal GSA (truth) | our default (halves mapped first) | the pre-encoder default (190 NC, E069), E047's SemiBin2, VAMB, MetaBAT2 |
| D2 | Cohort, `prjna820119-megahit` (CheckM2; dev) | the taxonomy mode with reassembly (`configs/e078-taxonomy-reasm.yaml`), scored before and after reassembly; TaxVAMB (VAMB 5.0.4 `bin taxvamb`) on the same Metabuli GTDB R226 labels | each other; the default (325) and SemiBin2 (265) already measured |

**Held out, precisely.** The test sites were never scored after E052. The six people never
chose any part of the default (E070–E076 designed on the cohort and Oral real); E077 used them
to validate the reassembly option, so for reassembly they are not held out.

**Reported for every run:** NC (headline), MQ, Q (per-bin quality sum), bp-weighted purity
(truth sets), assigned fraction, the binner's runtime and peak memory on the same machine type
(c3d-highmem-16). CAMI sets also at the 2 kb floor, where the VAMB-family papers count.

**Statements fixed before the runs:**
- *Placement.* "Ahead of" or "behind" a tool only when NC differs by more than 3; otherwise
  "level". Published numbers are cited as published, never mixed into our ranks.
- *Regression on gold-standard contigs* (D055, D062 revisit triggers): the default more than
  3 NC below the pre-encoder default on GI (190) or marine (299), or purity lower by more than
  0.005. It is reported as a limitation of v1 and starts v1.1; it does not change v1.
- *No design choice follows from A or B* (rule 1). The taxonomy mode and reassembly are reported
  apart from the fair comparisons (a reference database; a generic add-on).

**COMEBin** (the owner approved "on a GPU, or Kaggle if none is free"). The six people have about
310,000 contigs over 1 kb; COMEBin's paper needs about 6 hours on a fast GPU for 250,000, so a
Spot T4 here would cost about $4–8, beyond this budget. It therefore runs free (Kaggle or the
owner's new Mac) as a later addendum on the same contigs and reads; CAMI's published COMEBin
numbers stand meanwhile.

**Jobs and money** (c3d-highmem-16 Spot with a pd-balanced job disk, about $0.30/hour; every job
resumes from the bucket after a reclaim and stops itself at its cap):

| Job | Parts | Estimate | Cap |
| --- | --- | --- | --- |
| 1 | A | about 5.5 h, about $1.7 | 9 h |
| 2 | B | about 6.5 h, about $2 | 10 h |
| 3 | C | about 6–10 h, about $2–3 | 14 h |
| 4 | D1, then D2 | about 9 h, about $2.7 | 12 h |

About $9 in all. D runs last because it is the reserve: if jobs 1–3 cost more than $7.5, job 4
runs D1 only, and D2 waits for the owner.

## Results

Every number below has its run id in `results/runs.jsonl`. "Ours" is the released default
(D062) from commits 7e200eb (A), 0c3549a (B), 62d6018 (C) and 2d8d372 (D); `src/binner` and
`configs/default.yaml` are identical in all four. Baselines in B ran from 62d6018.

### A. Sealed CAMI II test sites (truth; one access each, `results/test-ledger.jsonl`)

| Urogenital (9 samples) | NC | MQ | purity | assigned | NC ≥ 2 kb |
| --- | ---: | ---: | ---: | ---: | ---: |
| **ours** (`20261227T234444Z-aa4f18`) | **152** | **178** | **0.966** | **0.847** | **163** |
| v0, M2 (E052, `20261203T231642Z-3a7d1d`) | 125 | 168 | 0.960 | 0.747 | 136 |
| SemiBin2 (E052, `20261204T013010Z-735357`) | 113 | 145 | 0.916 | 0.778 | 117 |
| VAMB (E052, `20261204T012948Z-b8224a`) | 102 | 133 | 0.868 | 0.770 | 111 |
| MetaBAT2 (E052, `20261204T013348Z-45569f`) | 96 | 126 | 0.887 | 0.735 | 102 |
| *published, TaxVAMB 2026, ≥ 2 kb:* TaxVAMB / VAMB / COMEBin / MetaBAT2 | | | | | *142–154 / 124 / 116 / 71* |

| Airways (10 samples) | NC | MQ | purity | assigned | NC ≥ 2 kb |
| --- | ---: | ---: | ---: | ---: | ---: |
| **ours** (`20261228T035741Z-780544`) | **163** | **223** | 0.948 | **0.455** | 185 |
| v0, M2 (E052, `20261203T224703Z-b2e617`) | 125 | 190 | **0.961** | 0.356 | 163 |
| SemiBin2 (E052, `20261204T020842Z-546524`) | 103 | 171 | 0.805 | 0.433 | 111 |
| VAMB (E052, `20261204T004512Z-340b75`) | 81 | 139 | 0.781 | 0.378 | 107 |
| MetaBAT2 (E052, `20261204T010427Z-15a6c2`) | 60 | 108 | 0.739 | 0.323 | 65 |
| *published, TaxVAMB 2026, ≥ 2 kb:* TaxVAMB / COMEBin | | | | | ***238** / 145* |

- Ours is ahead of SemiBin2, VAMB and MetaBAT2 on both sites, by 39 and 60 NC over SemiBin2,
  with higher purity. Since M2 (v0) the default gained 27 and 38 NC.
- Against published numbers at ≥ 2 kb (other evaluator runs, labelled): above COMEBin on both
  (163 vs 116; 185 vs 145) and level with or above TaxVAMB on Urogenital (163 vs 142–154).
  TaxVAMB's 238 on Airways is far above ours; it uses reference taxonomy, so its fair rival is
  our taxonomy mode, which was not run on the sealed sites (D2 planned the two on the cohort;
  TaxVAMB's CPU run there did not fit, see D2).

### B. Six held-out people (real reads; CheckM2 1.1.0)

| prjna820119-megahit-n6 | NC | MQ | Q | bins | runtime | peak memory |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **ours** (`20261228T063015Z-c8f3e6`) | **223** | **369** | **286.8** | 537 | 79 min | 10 GB |
| SemiBin2 2.6.1 (`20261228T112628Z-0f88af`) | 165 | 355 | 272.3 | 660 | 152 min | 23 GB |
| SemiBin2 before reclustering (`20261228T112850Z-1494e8`) | 150 | 335 | 255.7 | 649 | | |
| VAMB 5.0.4 (`20261228T124739Z-a35deb`) | 119 | 324 | 244.4 | 491 | 49 min | 1 GB |
| MetaBAT2 2.18 (`20261228T131031Z-d63505`) | 52 | 229 | 160.3 | 797 | 4 min | |

- Ours is ahead of every tool run: +58 NC over SemiBin2 (+35%), and ahead on every one of the
  six people (D26 42 vs 25, D11 39 vs 25, D21 39 vs 33, D23 39 vs 28, D5 34 vs 30, D19 30 vs 24).
  MQ and Q also lead, so the NC gain is not bins pushed over the line at the expense of others.
- The lead is larger than on the development cohort (+23%: 325 vs 265), so the cohort-tuned
  upgrades did not overfit it.
- Ours takes half SemiBin2's time and less than half its memory on the same machine.
- COMEBin is not yet run here (see the plan); it is the one strong rival still unmeasured on
  real reads.

### C. Marine GSA (truth; the non-human site)

| cami2-marine (10 samples) | NC | MQ | Q | purity | assigned | NC ≥ 2 kb | runtime |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ours (`20261228T152942Z-61efc3`) | 282 | 341 | 311.7 | 0.974 | 0.654 | 249 | 380 min |
| pre-encoder default (D046; `20261212T232303Z-f2291a`) | **299** | **356** | **326.8** | **0.986** | **0.669** | **254** | 205 min |
| SemiBin2 (E064, `20261211T211259Z-be3221`) | 122 | 173 | | 0.961 | 0.278 | 139 | |

- Ours is 2.3 times SemiBin2's NC.
- **A regression by the rule fixed before the runs:** 17 NC (and 0.012 purity) below the
  pre-encoder default. The encoder, chosen on human gut reads, costs on marine's gold-standard
  contigs, and it nearly doubles the runtime here (the encoder's features take 135 minutes on
  18 million contigs).
- Published marine numbers are not placed: COMEBin's 337 NC is on the pooled co-assembly GSA (a
  different input), and CompleteBin reports its per-sample multi-sample results relative to the
  second-best tool and its own upper bound.

### D1. Gastrointestinal GSA (truth; the encoder's before and after)

| cami2-gastrointestinal (10 samples) | NC | MQ | purity | assigned | NC ≥ 2 kb |
| --- | ---: | ---: | ---: | ---: | ---: |
| ours (`20261228T232424Z-a0af76`) | **192** | **212** | 0.969 | 0.894 | **199** |
| pre-encoder default (E069, `20261218T002839Z-6039d5`) | 190 | 211 | **0.981** | **0.898** | 196 |
| SemiBin2 (E047, `20261130T120351Z-ddeff6`) | 153 | 181 | 0.896 | 0.856 | 159 |
| VAMB (E047, `20261130T041644Z-114207`) | 125 | 151 | 0.796 | 0.854 | 140 |
| MetaBAT2 (E047, `20261130T042405Z-30b16d`) | 111 | 149 | 0.804 | 0.824 | 114 |

- NC level with the pre-encoder default (+2), and ahead of SemiBin2 by 39.
- **Purity is 0.012 lower**, beyond the 0.005 line: a regression by the pre-written rule, the
  same size as on marine. On gold-standard contigs the encoder trades a little purity for no
  NC gain; on real reads (B, the cohort, Oral real) it is the source of the lead.
- The comparison is like for like: both runs bin with the card's depth (E060 mapped it with
  strobealign `-M 100`); only the encoder's halves come from E078's mapping (`-M 200`).

### D2. The tool's strongest setting on the cohort (development data)

| prjna820119-megahit (8 people) | NC | MQ | Q | bins | binner runtime |
| --- | ---: | ---: | ---: | ---: | ---: |
| **ours, taxonomy mode with reassembly** (`20261229T002759Z-6f5f89`) | **371** | **585** | **476.2** | 778 | 226 min (122 + 104 reassembly) |
| ours, taxonomy mode (the same run before reassembly, `20261229T051946Z-36879e`) | 338 | 572 | 444.2 | 778 | 122 min |
| ours, default with reassembly (E077's first recipe, seed 20, `20261226T014145Z-5359bc`) | 347 | 534 | 434.3 | 760 | 535 min |
| ours, default (D062; E076, seed 8, `20261224T232119Z-df8f67`) | 325 | 540 | 415.5 | 762 | 122 min |
| SemiBin2 2.6.1 (E070, `20261219T050542Z-4405ef`) | 265 | 520 | 398.2 | 945 | 171 min |

- The taxonomy mode with reassembly is the tool's strongest setting: 371 NC, 46 above the
  default and 106 (40%) above SemiBin2, with the highest MQ and Q. The taxonomy mode adds 13 over
  the default (seeds differ; run-to-run spread is 2–3), and reassembly adds 33 more, the same
  gain as on the default in E077 (315 → 347). The two gains add up.
- **Reassembly's stage time is now measured: 104 minutes** with D061's recipe (two SPAdes rounds
  at 50x), against 103 projected from E077's probe and 413 for E077's first recipe. The probe's
  projection held on the same machine (C3D) and data, where E077's full runs had been 1.4–3.7
  times slower per pair. Peak memory stays at 13.7 GB. Metabuli's labels were made once in E070
  and are not in the runtime.
- Development data: the taxonomy mode (E076) and reassembly (E077) were both chosen on this
  cohort, so these gains are not held-out evidence.
- **TaxVAMB was not measured.** Its first job failed in 3 seconds on a harness bug (every baseline
  demanded SemiBin2's split-contig depth; fixed in 7d69355). The re-run
  (`20261229t052247z-e078-taxvamb`) was stopped after 1.3 hours: on CPU (16 C3D cores) Taxometer
  took 48 minutes (100 epochs, 30 s each), then TaxVAMB's VAE-VAE trained at 145 s an epoch on
  201,716 contigs. That projects to about 9 hours for its 300 epochs (VAMB's own run on the six
  people gained only 12% per batch-size doubling), beyond the job's cap and the milestone's
  money. Its partial log is in the bucket (`runs/E078/runs/E078-cohort-taxvamb/tool-stopped.log`).
  TaxVAMB joins COMEBin as a free GPU addendum.

## Verdict and next

**v1 leads every binner we ran, on every human dataset, held out or not.** Using the
pre-written rule (more than 3 NC is "ahead"):
- *Sealed test sites:* Urogenital 152 NC against SemiBin2's 113, the best tool run; Airways 163
  against 103. At ≥ 2 kb, above every published number on Urogenital (163; TaxVAMB 142–154) and
  second on Airways to TaxVAMB's published 238, a reference-assisted tool whose rival is our
  taxonomy mode (not run on the sealed sites), and ahead of COMEBin's published 145.
- *Six held-out people:* 223 against SemiBin2's 165 (+35%), ahead on each person, in half the
  time and memory.
- *Marine:* 282 against SemiBin2's 122.
- *Cohort (development):* the default 325, the taxonomy mode with reassembly 371, SemiBin2 265.

**Two regressions by the rule fixed before the runs, both on gold-standard contigs:** marine
(17 NC and 0.012 purity below the pre-encoder default; runtime 380 against 205 minutes) and GI
(NC level, purity 0.012 lower). The encoder was chosen on real reads, where it is the source of
the lead (cohort 221 → 325 since E070); on CAMI's error-free contigs it trades a little purity.
By the rule this is a limitation of v1 and the first item of v1.1; it does not change v1.

**Not measured:** COMEBin and TaxVAMB on real reads (both need a GPU to finish in hours; they
become a free addendum on Kaggle or the owner's Mac). Published numbers come from other papers'
evaluator runs and are cited, labelled, never ranked with ours.

**Cost:** seven jobs, 31.3 VM-hours on c3d-highmem-16 Spot, about $9 (the plan said about $9;
job 4's TaxVAMB step failed on a harness bug and its re-run was stopped at 1.2 hours).

**Next:** the v1.0 release (D064): the default (D062) as shipped, the taxonomy mode and
reassembly as options, this note's numbers in the README. Then free work: the COMEBin and TaxVAMB
addendum, and the encoder's purity on gold-standard contigs (v1.1).
