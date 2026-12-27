# E078 — The M3 milestone: where v1 stands among today's binners

Status: running (2026-12-28) · Verdict: — · Datasets: cami2-airways, cami2-urogenital (test,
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

(pending)

## Verdict and next

(pending)
