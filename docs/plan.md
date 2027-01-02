# Plan

A living roadmap. The steps to the preprint come first; the finished milestones
(M0 to M3) are below them, unchanged. Plan the next step in detail and later
ones loosely, and rewrite this file when evidence changes direction (record the
reason in [decisions.md](decisions.md)). The current step and its prompt live in
`STATE.md`.

## The goal: a preprint on CloverBin (D069, 2027-01-01)

The owner publishes a preprint that describes CloverBin, shows where it leads
and where it does not, and shows what each of its steps adds.

**Done when** the preprint is online with a DOI, the exact version it describes
is released, its data and bins are archived, and every number in it has a run id.

**Three rules for the road there:**
1. **Upgrades come first, but they never hold up the paper.** v1.0.1 is good enough to
   write about. P4 ends on a day, not on a result, and then we freeze (D072).
2. **The paper's own numbers are made once, on the frozen version** (P6).
   Numbers from before then guide us and can appear as history.
3. **The claims follow the evidence.** The main claim is chosen after P3, not
   before.

The steps are called P0 to P8 (P for preprint), because "M5" now means the
owner's Mac. The table is in working order, so the numbers jump (D072).

| Step | What | Where it runs | Waits for |
| --- | --- | --- | --- |
| **P0** | Save what the cloud account holds (**done 2027-01-02**); delete it on 2027-01-11 | Mac | nothing |
| **P1** | Make the M5 a benchmark machine we can trust | Mac | P0 for the real cohorts |
| **P2a** | Check that our scoring is right and the rivals were run fairly; correct our public claims | Mac | nothing |
| **P4** | **Upgrade the binning itself.** The main work of Oracle's days 1 to 20. Its first experiment is a small piece of P3 | Mac first, then Oracle | P1, P2a and P5's new test study, chosen |
| **P2b** | The rest of the audit: bad inputs, silent failures, security | Mac | nothing; before the freeze |
| **P5** | Strong rivals and a second real study | Kaggle (GPU), Oracle, Mac | P0 |
| **P3** | The rest: is the co-assembly step new, and what may we claim? | Oracle, Mac | P4 |
| **P6** | Freeze the version; benchmark and ablation runs. From about day 21 | Oracle | P2 to P5 |
| **P7** | Write | the agent drafts, the owner directs and reviews | P6 (the outline can start now) |
| **P8** | Post, archive and announce | the owner | P7 and a place to post |

*Money:* the remaining credits pay for storage and P0's download. Everything else
uses free compute or the owner's Mac (next section). *Dates:* only P0 has one. The
owner picks the day Oracle's 30 days start, once the list below is done.

### Compute: where the runs happen (D070, D071)

**What we need:** roughly 200 hours on 16 vCPUs (about 3,200 vCPU-hours) for P3 to P6, and
10 to 20 GPU-hours for COMEBin and TaxVAMB. This is a rough estimate. It comes from E078 (one
seed of everything took 31.3 VM-hours) and P6's 60 hours for the ablation; P6 is about 120 of
the 200.

**Where: Oracle's free trial** (the owner's choice, D071): $300 for 30 days, and no charge
unless the account is upgraded, which we never do. Limits, sources and the sign-up checklist:
[cloud.md](cloud.md), "Oracle's free trial".
- *Enough?* On paper, yes. One of its largest trial machines (12 vCPUs, 72 GB) costs about
  $0.32/hour, and several can run at once. Keep about $90 for P3, P5 and P6. The other $210 is
  for upgrades: testing one version on the cohort and Oral's real assembly with three seeds
  costs about $4, so about 50 such tests (estimates; the first day shows the real speed).
- *The 30 days are the real limit,* and they start at sign-up. Google's $300 was spread over
  about three months. So the ideas must be ready before the clock starts.
- *No GPUs on the trial:* COMEBin and TaxVAMB run on Kaggle.

**Before the owner signs up:**
1. P0, P1 and P2a are done, and every dataset the runs need is on the Mac.
2. **A ranked list of upgrade ideas,** each with an estimate of the most it could gain and a
   first small test on the Mac.
3. The time series (P3) is chosen, and the second study (P5) is chosen and sealed.
4. The job script for Oracle is written. It must stop its machine through Oracle's tool, because a
   power-off does not stop the billing (cloud.md).

**The 30 days: a starting plan, not a schedule (D072).** We look at it again about once a week.

| Days | What |
| --- | --- |
| 1 | A short test run: setup, speed, same bins twice |
| 1–20 | Upgrades (P4), starting with the co-assembly step on samples that share strains |
| 21–26 | Freeze, then the benchmark and ablation (P6): about 160 hours on one machine, three days on two or three |
| 27–30 | Buffer |
| After the trial | Writing (P7). It needs no cloud |

*Freeze earlier* if upgrades stop paying off: for example, when two experiments in a row, each with
a promising estimate, bring nothing beyond the seed spread. The paper's runs then start at once,
and the owner may use the rest of the credits for another project. *Freeze later* only if the paper's
runs still fit with a few days to spare. Copy results to the Mac every day, because Oracle deletes
them after the trial.

**If Oracle fails** (sign-up refused, or no free machines): Azure's trial, or UCloud if the
co-supervisor at SDU offers it.

**The Mac** does development, P1, P2 and short runs. No job longer than one night, and a break
between heavy jobs (the owner's rule). Split long work by dataset and seed, so that it can stop
and resume.

**If compute stays short, cut in this order,** and say so in the paper's limits: run time with
tens of samples; more than one seed on Marine; TaxVAMB on the cohort; P4's upgrades. **Do not
cut** three seeds on the main datasets, the ablation, or COMEBin on the six people: without
them the main claims do not stand.

### What we can claim today, and what is missing

| Claim | What we have | What a reviewer will ask |
| --- | --- | --- |
| **Finds more near-complete genomes** | Six held-out people 223 NC against SemiBin2's 165, ahead on each person; sealed Urogenital 152 against 113 and Airways 163 against 103 (E078) | COMEBin and TaxVAMB on real reads. A second study: all 14 real people come from one (PRJNA820119). More than one seed |
| **Gets the benefit of co-assembly without one** | Gold-standard Marine 163 → 299 NC (E065); MEGAHIT assemblies Oral 60 → 73 and Marine 55 → 88 (E066) | **On real gut data it added no NC genomes, twice:** 221 → 221 (E070) and 312 → 312 (E071), with 16 more MQ each time. And we never compared it with a real co-assembly (dropped on cost in E066) |
| **Light and fast** | 79 minutes and 10 GB against SemiBin2's 152 and 23 on six people, 16 vCPUs, no GPU (E078) | Times on a laptop, with tens of samples, and on large data (Marine took 380 minutes) |
| **Every step earns its place** | A gain measured for each step when it was added (tables below) | An ablation of the final version: one step removed at a time |

**One seed is not enough.** The same configuration gave 325, 323 and 315 NC on the
cohort and 75, 70 and 71 on Oral's real assembly (seeds 0, 8 and 20; E073, E076,
E077). The spread is up to 10 NC, not the "2–3" that E076 to E078 assumed. The
leads over SemiBin2 are far larger than that; gains of 5 to 10 NC are not. The
paper uses at least three seeds.

### P0: save what the cloud account holds (by 2027-01-12)

The credits end then, and storage goes to the owner's card (about $16 a month for the bucket
and two boot disks), so this comes first.
1. **The list (made, copied and checked on 2027-01-02).** The bucket holds 653 GB in 45,187 files. "To
   copy" leaves out files whose name and size match one on the Mac.

   | What | To copy |
   | --- | ---: |
   | Keep: prepared datasets (Airways, Urogenital, Marine, GI, the cohort, the six people) | 12.5 GB |
   | Keep: runs the paper may cite (E052, E066, E070 to E074, E076 to E078) | 35.2 GB |
   | Keep: other CloverBin runs, baselines, job logs | 4.9 GB |
   | Keep: CheckM2's database, the version our scores used | 3.1 GB |
   | Old: dl_binner's evidence (e009 to e043), the only copy | 36.6 GB |
   | **Total** | **92.2 GB** |
   | Leave: public reads (ENA and CAMI serve them) | 367 GB |
   | Leave: alignments that can be made again | 101 GB |
   | Leave: CheckM2's temporary files (the scores are kept) | 63 GB |
   | Leave: per-read tables from E057 (Gastrointestinal), E060 and E064 | 11 GB |

   *Cost:* nothing, if it stays under Google's
   [100 GB of free downloads a month](https://docs.cloud.google.com/free/docs/free-cloud-features)
   from North American buckets. Above that, about $0.12 per GB.

   *Added after the copy:* E057's per-read tables for Oral and Skin (4.2 GB), because their Mac copies
   were deleted on 2026-12-26 and only the bucket had them, and the reads' small quality reports
   (9 MB). The tables left behind can be made again from the public reads: E060's and E064's with
   stock strobealign and our depth step, E057's with the patch in `experiments/E057-strain-aware-depth/`.
2. **Done 2027-01-02:** every file in `data/gcs-archive/` matches Google's checksum, including those
   that were already on the Mac.
3. **On 2027-01-11, not before:** delete the bucket, both VMs with their disks, and the machine
   image (owner's decision, 2027-01-02: until then we may still find that we need something). The
   bucket's soft-delete policy keeps deleted files, and bills them, for 7 more days, so switch it
   off first. The owner wants no second copy of the archive for now.

**Done when** every dataset and every cited run is on the Mac with a matching checksum (2027-01-02),
and nothing on Google can bill the owner's card after the credits end.

### P1: make the M5 a benchmark machine we can trust

The M5 trains slightly different networks than the cloud VM (`STATE.md`). Development
runs on it, and so does the paper's benchmark if no free cloud works out, so check it
first. Whichever machine P6 uses, all its CloverBin runs use that one.
- **Our binner:** `configs/default.yaml` on `cami2-oral-megahit` with three seeds,
  against the logged 76 NC (E076) and the spread above.
  *Pass rule (written 2027-01-02, before any run):* the cloud VM's four runs gave 70 to 76 NC
  (mean 73), 104 to 111 MQ and purity 0.843 to 0.845 (`20261223T025721Z-3f1f0c`,
  `20261225T015454Z-2bf3f5`, `20261225T025122Z-69dc1e`, `20261226T192618Z-a3cef1`). The M5 passes if its
  three seeds average at least 70 NC, 104 MQ and purity 0.835, with no seed below 67 NC. If it
  fails, find out why before using it for development. Run one seed first, for the time and memory.
- **CheckM2 on the Mac.** Real cohorts cannot be scored without it, and our
  environment for it is Linux-only. Bioconda's package is platform-independent
  but untested here. Check: re-score the six people's saved bins and get 223.
- **The baselines on the Mac:** SemiBin2 on `cami2-oral-megahit` against its
  logged 41 NC. Note that SemiBin2 2.6.2 is out and we ran 2.6.1.
- **Time and memory** of each run, to plan P3 to P6.
- **Installation as a user:** `pip install` and `conda install` on Apple Silicon.

**Done when** the three checks pass, or we know why not and have another route.

### P2: audit and harden (P2a before the upgrades, P2b before the freeze)

A bug found after the preprint is worse than one found before it, so this comes
before any number for the paper. Read all of `src/cloverbin` (about 10,000 lines)
and the scoring code in `src/binbench`.
- **Inputs that go wrong:** empty or cut-off files, one sample, one contig,
  duplicate or odd contig names, lower-case or non-ACGT bases, Windows line
  ends, spaces in paths, samples with almost no reads, tables that do not match.
- **Silent failures:** a wrong result without an error. Workers that die, a full
  disk, interrupted and resumed runs, old cache files reused, steps that are
  skipped without saying so.
- **P2a, correctness of the numbers:** re-derive NC, MQ and purity for a few runs with
  an independent script, and check that every baseline got the input its authors
  recommend. An error here would mislead every upgrade decision, so it comes first.
- **Security and privacy:** file names from user input, downloads, temporary
  files, and personal or account details in the public repository. Known from a
  first scan (2027-01-01): the encoder loads its checkpoints with
  `torch.load(weights_only=False)`, which can run code from a tampered cache
  file; 28 tracked files name the cloud bucket; one holds a local user path.
- **P2a, public claims.** Check every sentence of the README against the run log. One
  is known to be wrong: it says the sealed sites were "scored once, at the end".
  They were opened twice, on 3–4 December with v0 and the baselines (E052) and on
  27–28 December with v1 (E078; `results/test-ledger.jsonl`).

**Rule:** a fix must leave the bins on the mock data and one benchmark unchanged.
A fix that changes bins gets its own experiment note and decision.
**Done when** every finding is fixed or listed as a known limit, each fix has a
test, and a patch release is out.

### P3: does the co-assembly step earn its place on real data?

This is the step the tool is named after and the one most likely to be new, so
the paper depends on it. Its likely limit is already known: it needs samples that
share strains (E070), and different people rarely do. Time points from the same
person do.

1. **What is new (reading, no runs).** Related work found so far:
   - *Tully et al. 2018* (Sci. Data 5:170203) already merged contigs of several
     samples by overlap (Minimus2, ≥ 100 bp at ≥ 95% identity) and binned the
     merged contigs.
   - *PlasMAAG 2026* (Nat. Biotechnol.) links contigs across samples in an
     assembly–alignment graph to guide a contrastive VAE, for plasmids.
   - *MAGmax 2025* (Bioinformatics) merges and reassembles bins of one genome
     from several samples.
   - *What appears to be ours:* the merged pieces only serve as evidence, so
     every bin still holds one sample's contigs; the overlap tolerance is
     calibrated from the run itself; and each sample keeps the better of two
     versions of a genome. Confirm this with a proper literature search, and
     claim no more than it supports.
2. **The step on and off, with today's default.** It has not been measured with
   the two-network encoder. Oral and Marine real assemblies and the cohort.
3. **Samples that share strains (first experiment of P4).** It shows whether upgrades should go to
   this step or elsewhere. A public gut time series with several time
   points per person, the step on and off. Candidates to check: Sharon et al.
   2013 (one infant, 11 samples) and HMP2/IBDMDB (many people over time).
4. **Against a real co-assembly** of the same samples: genomes recovered, hours
   and memory. Without this we cannot say we solve the co-assembly trade-off.
5. **Strain purity (the owner's idea).** On simulated reads, 21–27% of Oral's
   links joined two genomes, yet the bins got purer (E066). On real data, map
   each sample's reads to its bins and count variable positions: many mean mixed
   strains. Step on against off, and CloverBin against SemiBin2.

**Then choose the main claim** (write the exact rule before the runs):
- *It helps where samples share strains:* it leads the paper, with that condition
  in the abstract.
- *It does not:* the paper leads with recovery and low cost, reports this step
  with its limits, and we consider making it optional, since it roughly doubled
  the run time on the cohort in E070.

### P4: upgrade the binning itself (v1.1)

- **Only upgrades of our own binning count:** encoder, clustering, selection,
  recruitment or the co-assembly step. No add-on that any binner could use
  (E077's lesson).
- **Estimate the ceiling first:** what would the change gain if it worked
  perfectly with the evidence it uses (E074 and E075's lesson)?
- **Develop on dev data only,** with at least three seeds.
- **Candidates:** the encoder's purity on gold-standard contigs (Marine −17 NC
  and −0.012 purity, E078), whatever P3 shows, and the run time of large datasets.
- **Rank before the trial starts:** most likely gain first, each tried small on the Mac.
- **Stop** around day 20, or earlier when upgrades stop paying off ("Compute"), and
  freeze the best version even if that is v1.0's binning.

### P5: strong rivals and a second real study

None of this depends on our version, so it can run beside P2 to P4.
- **COMEBin on the six held-out people.** The most important missing comparison:
  a strong, recent binner we have not managed to run yet (E048). It needs a GPU
  (Kaggle's are free: 4 CPU cores, 29 GB memory, 12 hours a session)
  and the people's reads from ENA.
- **TaxVAMB on the cohort,** which already has the taxonomic labels it needs,
  against our taxonomy mode. Its published 238 NC on Airways (≥ 2 kb) beats our
  default's 185, and the paper must say so.
- **A second real study as a new sealed test set:** another research group, and
  ideally another body site or country. Choose and seal it before P4 starts, and
  score it once, in P6.

### P6: freeze, then run the paper's experiments

1. Tag the version. After this, only bug fixes.
2. **Benchmark:** CloverBin with at least three seeds and every baseline, on the
   sealed sites, the six people, the new study and the dev sets (marked as such).
   NC, MQ, purity where truth exists, time and memory on one machine.
3. **Ablation:** the full version, and the version without one step at a time.
   Each is a config change, so no new code is needed:

   | Left out | Config |
   | --- | --- |
   | The contrastive encoder (raw 4-mers and depth instead) | `features: v0` |
   | The second network | `encoder_members: 1` |
   | The short-fragment views | `encoder_fragments: 0` |
   | Recruitment and fusion | `recruit: off` |
   | The co-assembly step | `pooled: off` |
   | The pool of many clusterings | one percentile, bandwidth and resolution |

   Seven versions with three seeds on the cohort and Oral's real assembly take
   about 60 hours at the cloud VM's speed, less if trained networks are reused.
   P1 gives the Mac's time.
4. **Scale:** run time and memory from a few samples to tens.

**Done when** every table and figure is drawn by a script from the run log.

### P7: write

**The agent drafts, the owner directs, reviews and answers for it** (the owner's
decision, D070). The steps:
1. **The owner's own points first.** The agent asks about eight short questions: which
   problem matters, what the results mean, where the tool falls short, what comes next. The
   answers are the basis of the introduction and discussion.
2. The agent drafts from the run log and the experiment notes. Every number carries a run
   id, and every reference is opened and read before it is cited.
3. **The owner's review is a real check, not only a proofread:** can I defend this claim,
   does the cited paper say this, is a limit missing? Our own records had two mistakes in
   December (the README's "scored once", the seed spread), so this step is needed.
4. The paper states that AI agents wrote the code and drafted the text, and that the owner
   directed and checked both.

*What the servers and journals say about AI-drafted text (read 2027-01-01):*

| Where | Rule |
| --- | --- |
| arXiv | [Allowed if reported](https://info.arxiv.org/help/moderation/index.html); the author answers for every word. One of its chairs [announced a one-year ban](https://www.404media.co/new-arxiv-rules-ai-generated-papers-ban/) in May 2026 for papers with signs of unchecked AI output; we did not find it on arXiv's own pages |
| bioRxiv | [openRxiv](https://openrxiv.org/approach-to-ai/) expects the author to shape and stand behind the work, and may decline "entirely AI-generated discussion/conclusions". Step 1 exists for this reason |
| JOSS | [Allowed](https://joss.readthedocs.io/en/latest/policies.html), with a required disclosure section |
| *Bioinformatics* (Oxford) | [Not allowed](https://academic.oup.com/bioinformatics/pages/author-guidelines) to draft a paper with an LLM from a prompt. **Our way of writing rules this journal out**, and others that follow the ISCB policy |

**Format: a short full paper.** About 3,000 words, four or five figures and one or two tables,
with the rest in a supplement: abstract, a half-page introduction, results, a short discussion
with the limits, methods, availability, AI statement.
- *Not the two-page software note.* [Binette's preprint](https://www.biorxiv.org/content/10.1101/2024.04.20.585171v1.full)
  has about 900 words and one benchmark. That suits a tool that refines other binners' bins.
  CloverBin claims a new method and better results than strong rivals, so readers need the
  method, the comparisons and the ablation. bioRxiv also asks for methods and results.
- *Not a 10-page paper with a long review of the field.* It adds work and no evidence.

**The paper describes one version, and that is normal.** It names the frozen version, and the
README shows what changed since. Both servers take revised versions of a preprint, so a large
improvement can become version 2 of the paper. Development goes on after the freeze; only the
paper's version stands still.

| Part | State |
| --- | --- |
| Fig. 1: how CloverBin works | exists (`docs/figures/architecture.png`) |
| Fig. 2: genomes recovered, held-out people and sealed sites | draft exists; needs COMEBin, the second study and seeds |
| Fig. 3: the co-assembly step: when it helps, and against a real co-assembly | P3 |
| Fig. 4: what each step adds (ablation) | P6 |
| Fig. 5: time, memory and scaling | draft exists for six people |
| Table: datasets, with their role (development or held out) | from the cards |
| Supplement: how the method grew, and ideas that failed | from `experiments/` |
| Limits: simulated-contig purity, human gut focus, unrelated samples | known |

The failed ideas are worth a supplement: a learned linker (E068), a bin cleaner
(E074), extra evidence for look-alike contigs (E075) and more. Few papers report
them, and they save others the work.

Before posting, ask at least one experienced person in the field to read it.

### P8: post, archive, announce

- Release the frozen version on GitHub, PyPI and Bioconda.
- Archive the paper's bins, scores and run log with a DOI (Zenodo).
- Post the preprint; link it from the README, `CITATION.cff` and the packages.
- Then, if wanted: a website, and a journal.

### Where to post: start on this now

It costs nothing, may take weeks, and decides what is possible. Pages read on
2027-01-01; check them again before submitting.

| Server | Can an independent researcher post? |
| --- | --- |
| **bioRxiv** | **Probably not alone.** Its submission guide asks for an affiliation with an organisation that provides oversight, and [openRxiv's policy](https://openrxiv.org/approach-to-ai/) (October 2026) repeats it. One institute [published its rejection](https://icsacinstitute.org/cases/biorxiv-2026-08/) from August 2026 (its own account), where bioRxiv asked for a principal investigator at an established institution. The same page found one later preprint listed as "Independent Researcher", so the practice is unclear |
| **arXiv** (q-bio.GN) | **Yes, with an endorsement.** "Independent" is [accepted as the organisation](https://info.arxiv.org/help/registerhelp.html), but a first paper needs [a personal endorsement](https://info.arxiv.org/help/endorsement.html) from an established arXiv author in the field |
| **Preprints.org** | Its [author page](https://www.preprints.org/instructions-for-authors) names no affiliation rule, only an institutional email "where possible" |
| **Zenodo** | [Anyone can register](https://about.zenodo.org/policies/) and upload. No screening, and harder to discover. A fallback, and the place for the data |

**The owner's first steps:**
1. Write to the former co-supervisor at SDU (the owner already plans to). One email can ask
   about two things: reading the manuscript, as a co-author if they contribute for real;
   and endorsing an arXiv submission. We do not ask for compute (D071). A real guest affiliation at SDU, if they offer one, would also open bioRxiv.
2. Ask bioRxiv by email whether an independent researcher may submit.

**A peer-reviewed paper later: JOSS** (Journal of Open Source Software). It is free, allows a
preprint and AI use with disclosure, and its
[example paper](https://joss.readthedocs.io/en/latest/example_paper.html) lists an "Independent
Researcher". It wants 750 to 1,750 words that do not focus on new research results, so it adds
to the preprint and does not replace it. It requires
[more than six months](https://joss.readthedocs.io/en/latest/submitting.html) of public, steady
development. This repository is public since 2026-11-26, so the end of May 2027 at the earliest.

Never name an affiliation that is not real.

### What the run log already shows, step by step

History, not yet an ablation: one seed each, and the code and the read depth
changed between rows. NC genomes; the names are the labels in
`results/runs*.jsonl`.

*Gold-standard contigs (simulated, truth):*

| Version | Gastrointestinal | Oral | Marine | Run labels |
| --- | ---: | ---: | ---: | --- |
| First multi-sample version | 161 | 196 | – | `E051-sc` |
| + groups that tolerate repeated markers | 168 | 202 | – | `E053` |
| + strain-aware depth | 175 | 225 | 145 | `E060-sam`, `E064-sam` |
| + fusion and recruitment | 182 | 237 | – | `E062-recruit` |
| + learned recruiter | 188 | 244 | 163 | `E063-learned`, `E064-default` |
| + co-assembly step | 190 | 253 | 299 | `E065-joint-e2e` |
| + contrastive encoder (v1) | 192 | not run | 282 | `E078-gi`, `E078-marine` |

*Real assemblies (Oral and Marine: simulated reads, truth; cohort: real reads,
CheckM2):*

| Version | Oral | Marine | Cohort | Run labels |
| --- | ---: | ---: | ---: | --- |
| Before the co-assembly step | 60 | 55 | 221 | `E066-d043`, `E070-nopool` |
| + co-assembly step | 73 | 88 | 221 | `E066-a8`, `E070-default` |
| + contrastive encoder | 73 | 88 | 312 | `E071-oralreal-enc1k-pool`, `E071-marinereal-enc1k-pool`, `E071-full-enc1k-pool` |
| + two networks, faster training | 75 | – | 325 | `E073-val-pool-oral`, `E073-val-pool-cohort` |
| + short-fragment views (v1) | 76 | – | 325 | `E076-oral-frag-s8`, `E076-cohort-frag-s8` |

The same encoder without the co-assembly step gave 61 on Oral and 312 on the
cohort (E071). Two things stand out: the encoder is what made CloverBin strong on
real reads, and the co-assembly step is what made it strong on fragmented genomes
in samples that share them.

### After the preprint

The JOSS paper (from the end of May 2027). Long reads (CAMI III has them), a GPU option, a website, and other habitats than
the human body.

---

# Finished milestones

Kept as written at the time. Deadlines and "next" in these sections are history.

## M0: Foundation (done 2026-11-27)

What was built:
- a clean repository and agent rules;
- the harness: truth, AMBER-style metrics, dataset registry, run log and
  sealed-test guard;
- a floor baseline binner;
- tests and CI;
- a distillation of dl_binner's lessons.

## M1: Where do we stand? (done 2026-12-02)

Goal: trustworthy standard-metric numbers for the field and for us, so every
later decision is anchored. Done with two changes (D026, D027): COMEBin is
deferred and its published number stands, and tier 1 on the test sites moves
to M2's first milestone run.

1. **E044 (done 2026-11-27): our old best versus SemiBin2 on the standard
   metric** ([note](../experiments/E044-oral-standard-metric/README.md)).
   - On the pooled Oral GSA, E040 recovers 222 NC genomes against SemiBin2's
     150.
   - The lead is entirely genomes a single contig can recover: 162 of 162
     against 77.
   - SemiBin2 recovers more fragmented genomes: 73 against 60, and 107 against
     77 on contigs ≥ 2.5 kb.
   - dl_binner's weak part is grouping (it over-splits and leaves DNA
     unassigned). Its learner adds nothing over raw features on contigs
     ≥ 2.5 kb.
   - SemiBin2's weak part is purity.
   - The union of the two is 253 NC.
   - Verdict: no wholesale port; M2 below is rewritten accordingly.
2. **E045 (done 2026-11-28): can a truth-free selector harvest the
   complementarity?** Yes ([note](../experiments/E045-marker-selection/README.md)).
   - DAS Tool's selection over E032, SemiBin2 and SemiBin2 pre-reclustering
     bins, scored with SemiBin2's 107 markers, recovers 252 NC genomes. That
     includes 92 fragmented genomes, against a union of 253 (91).
   - Binette's reaches 251.
   - The marker score separates NC bins with AUC 0.985.
   - Selection is not the bottleneck; the candidate pool is (D022).
3. **Protocol, published numbers and the tool audit (done 2026-11-28, D023).**
   [benchmarks.md](benchmarks.md) now holds the settled protocol with
   sources, the published numbers and the audit.
   - *Headline:* multi-split on per-sample gold-standard assemblies of the five
     CAMI II toy human sites. Each sample is scored against its own truth, and
     NC counts distinct genomes.
   - *Two scored universes for every run:* all contigs (headline) and contigs
     ≥ 2 kb (the VAMB/TaxVAMB convention).
   - *Dev loop:* MAM on the first sample of Oral, Gastrointestinal and Skin.
   - *Published numbers:* mostly in figures. TaxVAMB's Fig. 2 has printed
     values for Oral and Urogenital, which become the harness validation
     target.
   - *Audit:* candidate generation in strong tools means many clusterings plus
     selection, marker cannot-links, marker-guided splits, fusion of partial
     bins and late short-contig recruitment.
4. **Cloud runner (done 2026-11-28).** `scripts/gcp.sh run` runs one command
   unattended at a pushed commit ([cloud.md](cloud.md)).
   - *What it does:* sets the machine type (up to 32 vCPUs) and a job disk,
     holds OS updates, logs to the bucket, and stops the VM on success,
     failure or the time limit. All three paths were tested.
   - *Pilot (benchmarks.md):* mapping takes about 1–3 minutes per sample on
     32 vCPUs. CAMI's download speed (11–14 MB/s) is now the bottleneck.
5. **Data preparation (done 2026-11-29).** Add `binbench prepare` for the CAMI II toy human sites.
   - *Result:* all eight datasets are ready, with cards and archived inputs:
     five multi-split sites (Oral with BAMs) and three MAM targets, which are
     also on the Mac. It took about 9 VM-hours and about $9 (benchmarks.md).
     Perfect bins give each dev dataset's ceiling (benchmarks.md).
   - *Changes from the plan below:* several downloads at once did not beat
     CAMI's per-client cap; the four sites without BAMs ran on n2-standard-16;
     Oral's BAMs stay in the bucket while COMEBin may still run (D027).
   - *Inputs:* per-sample reads, gold-standard assemblies and mappings.
     - Each read file comes as its 1 GiB Swift segments, each checked against
       its MD5; the server refuses byte ranges on the whole object.
     - Each download runs while the previous sample maps. Try 2–3 samples at
       once to see whether the server gives more than 14 MB/s.
   - *Depth:* strobealign `--aemb` for depth. BAMs only for COMEBin on
     multi-split Oral.
   - *Multi-split datasets:* concatenate each site's per-sample assemblies
     with sample prefixes, and map every sample to the concatenation.
   - *MAM datasets:* for the first sample of each dev site, map all of the
     site's samples to that sample's assembly.
   - *Harness change first, with tests (done 2026-11-28).* Multi-split
     genomes are scored per sample (`S6|OTU_97.x`). NC counts distinct
     genomes, and genome–sample pairs are reported too. `binbench` scores both
     universes (all contigs and ≥ 2 kb) in every run.
   - *Order:* the Oral MAM target first, so the dev loop has data within
     about a day. Then multi-split Oral (harness validation), then
     Gastrointestinal and Skin, then the test sites (Airways, Urogenital),
     which stay sealed.
   - *Bookkeeping:* process one site at a time and delete its reads after
     mapping (since E047 the reads are mirrored in the bucket instead, D025).
     Record checksums and sizes in the cards. Archive the prepared inputs
     (not BAMs) to the bucket.
6. **Baselines in tiers** (done 2026-12-02; benchmarks.md says why several
   and what they cost).
   - *E046 (done 2026-11-29, D024):* the harness passes on multi-split Oral
     for SemiBin2 (172 against 178 at ≥ 2 kb), VAMB (181 against 198) and
     MetaBAT2 (lowest). COMEBin waits for a free T4.
   - *E047 (done 2026-11-30):* tier 1 on every dev dataset. SemiBin2 from
     split-contig depth is within 5% of its BAM run on Oral and leads on all
     contigs everywhere: multi-split Oral 156, Gastrointestinal 153, Skin 142;
     MAM targets 52, 21, 14 (benchmarks.md). The test sites' split-contig
     depth is prepared, not scored.
   - *E048 (done 2026-12-02, D027):* COMEBin deferred. The GPU set-up works,
     but the Spot T4 was preempted 30 seconds into COMEBin and no on-demand T4
     was free for 3 hours. Its published 206 at ≥ 2 kb stands.
   - *D026:* COMEBin on the MAM targets, TaxVAMB and tier 3 are not run; tier
     1 on the test sites runs with our binner at M2's first milestone.
   - *Tier 1:* SemiBin2, VAMB, MetaBAT2 and our floor, on every dev site and
     MAM target.
   - *Tier 2 (D025):* COMEBin on multi-split Oral with contigs ≥ 2 kb
     (TaxVAMB's pre-filter) and on the three MAM targets at its default;
     TaxVAMB if its taxonomy step fits.
   - *Tier 3, optional:* a CompleteBin CPU pilot of at most about 8 VM-hours,
     at its published settings (a run changed to fit is labelled as modified
     and kept out of headline comparisons); QuickBin if time remains.
   - *Validation rule (benchmarks.md):* on multi-split Oral at ≥ 2 kb, our
     SemiBin2, COMEBin and VAMB are each within ±15% of TaxVAMB's 178, 206
     and 198, and MetaBAT2 is the lowest of the four.
   - *Then:* one milestone run of tier 1 on the test sites fixes the reference
     numbers.

**Done when:** `binbench table` shows all baselines on every prepared dev site,
the published-number table is filled in, and E044 and E045 have verdicts.
Met on 2026-12-02 for tier 1 (E047), with COMEBin's number taken as published
(D027).

## M2: our first real binner in this repo (done 2026-12-04, D031)

E044 sets the shape of M2. Build these core stages in `src/binner`:
- **Representation.** Start with z-scored tetranucleotide frequencies and log
  depth. A learned representation (contrastive, multi-view; dl_binner's
  E016/E031 learner and the SemiBin2/COMEBin ideas) enters only if it beats
  that on E044's kNN diagnostic by ≥ 0.05 on contigs ≥ 2.5 kb. The old
  learner did not.
- **High-recall grouping** that joins a genome's fragments: graph or density
  clustering at several resolutions. This was dl_binner's weak part.
- **Marker-guided splitting** of merged clusters, as SemiBin2's reclustering
  does. That step took SemiBin2 from 46 to 73 fragmented NC genomes.
- **Ideas from the audit** ([benchmarks.md](benchmarks.md)):
  - many clusterings at several resolutions feeding the selector (CompleteBin,
    COMEBin, LorBin);
  - marker cannot-links during clustering;
  - fusion of partial bins (QuickBin), which targets E044's over-splitting;
  - late recruitment of short contigs, which the all-contigs universe
    rewards.
- **Candidate pool and selection.** Intact long contigs are candidate bins
  (dl_binner's strength: 162 of 162 single-contig genomes).
  - DAS Tool's trim-and-rescore selection, with SemiBin2's 107-family markers,
    runs over the whole pool (D022). In E045 it harvested 252 of a 253-genome
    union.
  - Since selection takes nearly every NC bin the pool offers, M2's effort
    goes into candidate generation.
  - Measure each candidate generator by its truth-assisted ceiling
    (E045's `ceiling.py`) and by what the selector then recovers.

Rebuild cleanly rather than copying the old code. Gate: clearly above the floor,
and approaching SemiBin2 on dev NC; on fragmented genomes, at least SemiBin2's
count.

**How M2 runs (D026).**
- Iterate on the three MAM targets on the Mac: 39,000–106,000 contigs each.
  The references there are SemiBin2's 52, 21 and 14 NC on all contigs, and
  the floor's 12, 1 and 0.
- Use the VM only to check a winner on the multi-split dev sites, with Spot
  VMs.
- *E049 (done 2026-12-03, D028):* the v0 pipeline in `src/binner`.
  - What it is: marker genes, a candidate pool of intact long contigs plus 96
    Leiden runs over TNF and weighted depth, and DAS Tool selection.
  - Result: 97 NC on all contigs (55, 21, 21) against SemiBin2's 87, and now
    `configs/default.yaml`.
  - Selection takes 97 of the pool's 105-genome ceiling, so the pool is the
    limit.
  - On fragment-required genomes v0 trails SemiBin2 (49 against 53); the gate
    is not met yet.
- *E050 (done 2026-12-03, D029):* grew the pool where E049's loss table
  pointed.
  - Kept: groups of long contigs along the kNN graph with marker
    cannot-links, and DAS Tool's size tie-break. Result: 113 NC (57, 28,
    28), and fragment-required 65 against SemiBin2's 53. The fragment gate
    is met on the MAM targets.
  - Dropped: node-size grids and marker-guided splitting.
  - The pool still misses short-contig genomes (31), composition twins (27)
    and contaminated genomes (13).
- *E051 (done 2026-12-03, D030):* v0's multi-split mode and its check on
  the multi-split dev sites, one Spot VM job (about $4).
  - Split-and-cluster (features over all samples, graph, Leiden grid and
    selection per sample) became the default; cluster-and-split stayed an
    option until E053 deleted it.
  - Result: 543 NC on all contigs (Oral 196, Gastrointestinal 161, Skin
    186) against SemiBin2's 451, and 611 against 491 at ≥ 2 kb.
    Fragment-required 367 against 323. **M2's gate is met** on every dev
    dataset.
  - The diagnostics name M3's first targets: a combined SC + CS pool, marker
    cannot-links that tolerate a few duplicated families, composition twins
    and short contigs.
- *E052 (done 2026-12-04, D031):* M2's first milestone run, the sealed
  test sites Airways and Urogenital opened once for v0 and tier 1 (one
  Spot VM job, about $3.3).
  - **The lead holds:** 250 NC on all contigs (125, 125) against
    SemiBin2's 216 (116%; dev 120%), 299 against 228 at ≥ 2 kb, and
    fragment-required 147 against 136. Every sanity check passed.
  - Grouping is level there: NC from multi-contig bins is 156 against 154.
    The lead comes from long-contig genomes and purity.
  - v0 is ahead of every published tool without taxonomy, but TaxVAMB's
    published 238 on Airways at ≥ 2 kb is well above v0's 163.
  - These numbers are the test sites' references for later milestones.

**Where the old code lives**, under `../dl_binner/src/dl_binner/`:
- `multiview/` and `bootstrap/`: the learner;
- `density/`: E023 grouping;
- `selection/` and `candidate/`: E032 selection;
- `io.py` and `runner.py`: old I/O.

Do not bring back without new evidence: the GLM hybrid (`hybrid/`), context
tokens (`context/`), taxonomy (`taxonomy/`), the competitive scorer
(`competitive/`) and the genome graph (`genomegraph/`).

## M3: past the best published numbers (opened 2026-12-04)

Goal: grow v0's candidate pool and representation where E051's dev
diagnostics lose genomes, and learn whether taxonomy is needed to reach
TaxVAMB's published numbers. Everything is decided on dev data and
published numbers; the test sites stay sealed until M3's milestone run.

**Where v0 stands.**
- *Dev:* 543 NC on all contigs on the multi-split sites at M3's start, 564
  after E053. Selection takes 95% of the pool's 570-genome ceiling (E051),
  so the pool is the limit.
- *Reachable genomes no candidate recovers (E051):* 119 short-contig, 113
  contaminated, 99 composition twins (58 on Oral), 39 long-contig.
- *Against TaxVAMB 2026 at ≥ 2 kb (published; our evaluator gives the same
  tool 90–99% of its count):* level on Oral, Gastrointestinal and
  Urogenital by ratio to SemiBin2; behind on Skin (247 against v0's 212)
  and Airways (238 against 163).

**Targets, in E051's order, each measured offline on the logged dev pools
first:**
1. **A combined SC + CS pool.** *Dropped (E053, D032).* On top of the
   tolerant groups CS adds 3–4 genomes, not the 14 it added to the strict
   pool, and on Oral it costs 102 minutes against SC's 30.
   Cluster-and-split is deleted from `src/binner`.
2. **Marker cannot-links that tolerate a few duplicated families.** *Done
   (E053, D032):* groups tolerating 4 duplicated families, added beside
   the strict ones, gain 21 NC (564 against 543), confirmed end to end by
   the VM job at no runtime cost; they are the default. Still open: 42
   long-contig pairs, half not kNN neighbours, half lost to single
   linkage's join order.
3. **Composition twins and short contigs: a better representation.** E054:
   160 of the 167 missed twin pairs are same-species strains whose depth
   profiles are nearly identical (likely cross-mapping), so a strain-aware
   depth is the first lever for twins; taxonomy cannot reach them.
   - *Strain-aware depth (E057, D036): drop EM over the concatenation;
     depth stays the lever.* The oracle depth gains +41 NC (71 twin pairs).
     EM over the ten-assembly concatenation scatters genomes (−20 NC beside,
     −85 replacing), because most reads tie between copies of one sequence
     in different assemblies. EM within each assembly separates 10 of
     GI's 19 twin pairs (card 1, oracle 17), but in v0 on GI it gives +1
     NC (oracle +14).
   - *Per-assembly EM depth (E058, D037): keep beside the card's depth.*
     +16 NC (564 → 580; GI +7, Oral +5, Skin +4); replacing the card's
     depth gives −2. Most of the gain is the ratio of the two depths (in how
     many assemblies a sequence occurs). It is M3's working depth on the
     multi-split dev sites (`files.depth_card_asm_em`). It enters the
     headline only through a truth-free depth step in `src/binner` that
     uses stock strobealign (SAM with secondary alignments). Still open
     toward the oracle (+41): ties by alignment score (which that step gives
     anyway), bin-informed EM, a non-redundant pan-assembly.
   - *A learned representation (E059, D038): drop for now.* 70–86% of raw
     features' wrong neighbours are another strain of the same species,
     including in the short-, mid- and long-contig loss classes. Supervised
     metric learning on held-out species (six models), and even labels on
     every genome's long contigs, do not beat raw features, so the
     self-supervised encoder did not run. The lever for twins and for most
     "short-contig" losses is strain-aware depth: the depth step comes next
     (E060). Measured headroom for later: recruiting unbinned contigs into
     their genome's bin would add up to +69 NC (≥ 1 kb) or +100 (≥ 500
     bp). Recruiting to the nearest bin centre fails on strains (9–42%
     precision), so recruitment, and a learned recruiter, follow the depth
     step.
   - *The depth step (E060, D039): keep; Skin confirmed it.*
     `binner depth` streams stock strobealign's SAM with secondary
     alignments and keeps each pair's placements tied at the best alignment
     score. Its 1/n and per-assembly EM columns (`sam`) give Oral 225 NC
     against 207 and Gastrointestinal 175 against 175 (H3₂ +18). Where
     strains differ (Oral), strain neighbours fall by 9% and the other
     wrong neighbours by 20%; Gastrointestinal's near-identical twins do not
     move. It is the product's depth step. It maps 3–8× slower than
     `--aemb`. Skin gives 203 against 198, so `sam` is the working depth
     on all three dev sites: 603 NC against 580 (`files.depth_sam`).
     Upstream depth work stops here for now.
   Candidates, cheapest first:
   - recruitment of short contigs into finished bins (QuickBin's residue,
     CompleteBin's 900 bp floor), which the all-contigs universe rewards
     (*E062, D041: keep, target 6*);
   - read-pair links between contigs, from the mirrored reads (QuickBin,
     METAMVGL, Binnacle). *Measured on CAMI (E061): absent.* Only
     0.01–0.04% of pairs link two contigs, mostly across genomes, because
     gold-standard contigs end where read coverage ends. Revisit on real
     assemblies;
   - a learned or pretrained representation (GenomeFace, COMEBin,
     SemiBin2), held to M2's rule: it must beat raw features on E044's kNN
     diagnostic. This includes genome language models and CompleteBin's
     transformer over TNF patches: the owner raised them as an upgrade for
     any part of binning, not only twins. In the owner's thesis, CompleteBin
     was best at recovering short contigs. *Measured in E059 (D038): no
     learned metric of these inputs beats raw features; pretrained
     reference models would be reference-assisted on CAMI II.*
4. **The taxonomy question.** *Headroom measured (E054, D033): keep.*
   - Perfect species labels on contigs ≥ 2 kb would add 63 NC (genus 26,
     species on every contig 116). Most of it is on Skin, and it comes from
     contaminated candidates, not twins.
   - A genome's own NCBI taxid (RefSeq overlap) would give +245: keep that
     leak out of any headline.
   - *Real classifier on Skin (E055, D034): keep.* Metabuli 1.2.0 with GTDB
     R226 species representatives; one extra candidate per species and
     sample gives 232 NC against 194 (+38; 267 against 220 at ≥ 2 kb),
     about half the oracle's gain for that use. Cannot-links, splits and
     kNN propagation lose to it with real labels. The mode is in
     `src/binner` (`taxonomy_candidates`, off by default) and reported apart
     from the headline.
   - *On every dev site (E056, D035): keep.* On Gastrointestinal and Oral,
     whose labels were never inspected, the unchanged mode gains +13 and +9
     NC (oracle +21 and +16). The three sites give 624 NC on all contigs
     against the reference-free 564, and 702 against 631 at ≥ 2 kb. The
     mode is v0's reference-assisted configuration, and it runs on the test
     sites at M3's milestone, beside the headline.
   - Open: genus candidates beside species ones, the only exploratory
     extra that gains on all three sites (+12 NC), need their own
     experiment before `src`. Crossing labels with the graph's clusters
     adds nothing.

5. **Recover the genomes the pool already holds: selection and candidate
   surgery (E061, D040: change).** Under the working depth (580 NC), 375 reachable
   genomes are missed: short-contig 124, contaminated 110, twin 80, "in
   pool, not selected" 33, mid-contig 17, long-contig 11. SemiBin2, VAMB
   and MetaBAT2 recover none of the short-contig losses and one twin
   between them; what they recover lies in "in pool, not selected" (10–17
   each) and "contaminated" (4–10 each). SemiBin2 recovers 37 of the 375
   (`experiments/E060-alignment-score-depth/next-targets.json`). So 143
   genomes are already more than 90% together in some candidate, and v0
   loses them after clustering. That revisits D022's premise that the pool,
   not the selection, is the limit. Candidates:
   - selection: a score aimed at the NC thresholds, a CheckM2-based
     estimate (as Binette uses), and a global choice (an integer program
     or beam search) against DAS Tool's greedy pick;
   - candidate surgery, added beside the pool: SemiBin2's marker-seeded
     k-means split (worth 44–80 NC per site to SemiBin2 itself),
     marker-driven recursive Leiden (adaptive resolution per candidate,
     E023's idea rebuilt), QuickBin-style leave-one-out purification, and
     CompleteBin's rule that drops short contigs carrying redundant
     markers.
   Each is measured offline on the logged pools first (E050: replaying
   selection on a run's pool reproduces its bins).
   - *Measured (E061, D040): change.* The best truth-free variant, SemiBin2's
     split in TNF plus S4 (exact marker ties go to the version that fits
     v0's kNN graph better), gains +7 NC over the three sites (603 → 610),
     with purity up on every site. S4 alone gives +5 and gains on every
     site. It stays a candidate to bundle with a later change to bins.
     Ranking marker-estimated NC candidates first (greedy or by integer
     program) loses on Skin. Recursive Leiden adds nothing, and marker-only
     purification collapses purity. Perfect selection would add +29 and
     truth-cleaned candidates +91. But true-label oracles show v0's
     features separate only a quarter (Oral) to a tenth (Skin) of the
     contaminated mixtures, so the pool is limited by the features.
6. **Complete bins with short contigs: recruitment (E062, D041: keep).**
   Under the `sam` depth, v0 misses 352 reachable genomes: short-contig 137,
   contaminated 93, twin 62, "in pool, not selected" 34, mid-contig 18,
   long-contig 8. E059's nearest-centre recruiter failed on strains (9–42%
   precision).
   - *Measured (E062, D041): keep.* Perfect recruitment would add +108 NC
     under `sam` (603 → 711): +37 from 500–999 bp contigs, +74 from
     unbinned eligible ones.
   - Three things gain together: E061's S4 tie-break; fusion, where a
     non-selected candidate that is a split-off piece of a bin's genome joins
     it; and a likelihood recruiter from 500 bp. Each selected bin is a
     genome model (negative-binomial reads per depth column and 4-mer
     composition) with background components as "none of these".
     Leave-one-bin-out calibration sets the rejection.
   - Together they give +29 (632; 690 at ≥ 2 kb), with purity down at most
     0.005 on every site, confirmed end to end. It is the default.
   - The learned recruiter (a classifier of v0's own bins with fragment
     views) beats the likelihood recruiter by 9 NC offline (+1, +3, +5) but
     costs purity, and it needs PyTorch (E063 resolved both: target 7).
   - Fusion merges markerless strain components on Skin (fixed in E063).
7. **The learned recruiter in the product, strain-aware fusion (E063, D042,
   D043: keep).**
   - *Diagnosed first:* fusion refused 14–25 Mb of genuine genome pieces
     per design site over one shared marker family, and merged strains whose
     per-assembly EM depth differs. The calibration's false accepts were
     half distant genomes, landing on bins covered in only 1–3 samples.
   - *Strain-aware fusion ("union"):* a candidate joins the bin the genome
     models prefer for ≥ 70% of its bp with the candidate removed; E062's
     pairs join only if their EM depth agrees.
   - *The learned recruiter:* a softmax regression of each sample's own
     components with fragment views, gated by the likelihood test's
     agreement and depth typicality. A linear model matched E062's network
     and was better calibrated, so it is numpy, not PyTorch (D042).
   - Together: +17 NC (649; GI 188, Oral 244, Skin 217), purity up on every
     site, the added bp 90–95% correct. It is the default.
   - Grouped calibration by depth support and designed strain outliers were
     tried and dropped.
8. **A diverse dev site: CAMI II marine (E064, D044: done).**
   - *Marine replaces Skin in the decision suite:* GI and Oral to design on,
     marine the holdout. This revises E064's Q4 rule at the owner's
     request: Skin shares 51% of its genomes with Oral by sequence. Skin
     stays a dev dataset outside the suite.
   - *The default holds there:* 163 NC against SemiBin2's 122. Every M3
     mechanism held or gained there (S4 neutral, recruitment +8, union
     fusion +1, learned recruiter +9).
   - *The loss diagnosis on all four sites:* the largest class is
     fragmented genomes, which need contigs under 500 bp (1,096 genomes),
     then those reachable only from 500 bp (148).
   - *Infrastructure:* a C3D Spot VM, about 2.7 times cheaper per vCPU.
   - *The owner moved M3's milestone run back;* the work continues on NC
     recovery.
9. **Fragmented genomes: the virtual co-assembly (E065, D045: keep).**
   - *Diagnosed first:* a genome that needs contigs under 500 bp was never
     90% sequenced in any one sample (0 of 552 on the human sites, 9 of
     marine's 544). It is a target only because AMBER sizes genomes by their
     assembled bp. With perfect labels on every neighbour, such contigs would
     add 22 NC on GI and Oral, 5 of them real.
   - *The missing evidence is in the other samples.* Contigs of all samples
     are merged into pieces along unambiguous exact overlaps, and v0 runs
     once more on the pieces. Each sample keeps the better version of a
     genome by marker quality.
   - *Result:* 742 NC on the suite against 595 (GI 190, Oral 253, marine 299
     against 163), purity within 0.0044 or better, no genome lost. It is the
     default.
   - *Measured and dropped:* v0's graph from 500 bp (+3 on GI, −5 on Oral, at
     three to four times the graph time).
10. **The virtual co-assembly on real assemblies (E066, D046: keep).**
    - *Why:* gold-standard contigs have no errors, and in simulation one wrong
      base per 10 kb cut linked pieces from 316 kb to 8 kb.
    - *Diagnosed first:* MEGAHIT per sample on Oral's and marine's reads gives
      contigs with about 1% errors at low coverage (CAMI II's reads carry 3.2%).
      Two contigs of one genome from two samples differ at about 2%,
      independently. Exact linking reaches almost nothing; an oracle that
      trusts every same-genome overlap would make 143 and 153 genomes reachable
      against 99 and 77 without linking.
    - *Result:* a calibrated error-tolerant linker (ε = 8 × the run's 10th
      percentile of cross-sample containment divergence) gives Oral's real
      assembly 73 NC against 60 and marine's 88 against 55, none lost, purity
      equal or up. The gold-standard suite stays at 742 (ε is 0 there).
      SemiBin2 gets 41 on Oral's real assembly. It is the default.
    - *Real-assembly sites join the decision suite* as a second tier
      (`cami2-oral-megahit` to design on, `cami2-marine-megahit` the holdout).

11. **Where real assemblies lose genomes (E067, D047: done).** On Oral's real assembly the
    default keeps 66 of 117 real genomes. The losses are bins mixed with other genomes and
    incomplete; chimeras, selection, graph propagation and a self-supervised encoder are
    measured and dropped. The next upgrade is chosen from the measured headroom.
12. **A learned linker (E068, D048: drop).** A classifier fitted on true labels separates one
    genome from two far better than divergence (AUC 0.85 against 0.74, from depth across
    samples), but its links make no more genomes reachable with clean pieces (117 against
    116; perfect decisions 147): pieces need about 99% right links, and the wrong
    candidates are strains. Truth-free labels from v0's bins were worse than divergence.
13. **Reference-assisted separation of mixed bins (E069, D049: keep as an opt-in mode).**
    With Metabuli + GTDB R226 labels, splitting each finished bin by genus gives Oral's real
    assembly 80 NC against 73 (none lost) and the gold-standard suite 751 against 742. On
    marine's real assembly (holdout) it gives 89 against 90 with MQ, Q and purity up.
    `configs/taxonomy.yaml` is the default plus the split. The default stays reference-free,
    because the reference is 378 GB. Species candidates (D034) and DNABERT-S as composition
    did not hold on real assemblies.
14. **A real cohort scored with CheckM2 (E070, D050: Q1 lost, Q2 keep).** On eight real
    human-gut samples (Han et al.'s Human gut II, our MEGAHIT assemblies) SemiBin2 gets 265
    NC against the default's 221; the taxonomy mode gets 242 and leads SemiBin2 on MQ, Q and
    species. For 68 of the 87 genomes we miss, no candidate in v0's pool is NC: real genomes
    vary in depth and GC within themselves, and v0's features cut those parts off. The real
    cohort joins the decision suite as a third tier (CheckM2).
15. **A learned representation for real data (E071, D053: keep).** Our own contrastive
    encoder (SemiBin2's training, reimplemented, embedding contigs from 1 kb) as v0's
    features gives the real cohort 312 NC against the default's 221 and SemiBin2's 265,
    with the pooled pass kept; the real-assembly tier holds (Oral 73 = 73, marine 88 against
    90, purity within 0.01). It is not yet the default: it is an experiment script.
16. **The encoder as a fast product stage (E072, D054: keep; speed not reached).** The
    encoder is in `src/binner`, split depth comes from `binner depth sample --halves`, and the
    default is v0 on the encoder with the pooled pass and a shorter Leiden grid: 309 NC on the
    real cohort, Oral real's purity held. Every cheaper training recipe lost NC; training still
    takes 98 minutes on the cohort.
17. **A stronger, faster encoder (E073, D055: keep).** Two encoders per sample trained with
    in-batch negatives (NT-Xent, as COMEBin), each with its own graph and Leiden grid, all
    clusters in one candidate pool: the real cohort gets 325 NC in 123 minutes (309 in 139),
    Oral real 75 in 55 minutes (71 in 142) with purity held. On held-out samples the recovery
    gain is small (+2 NC); the speed gain is solid. One in-batch member matches A0's encoder
    at a sixth to a twelfth of its training.
18. **A contig-level cleaner (E074, D057: drop).** CheckM2-scored selection and cleaning raise
    CheckM2's NC but not true NC (Oral real −4 and −12); the encoder's leftover contamination is
    real but looks like its host to every feature we have (supervised AUC 0.75–0.79). Kept as an
    experiment tool: `checkm2-counts`, CheckM2 from per-contig counts in seconds.
19. **New evidence for look-alike contigs (E075, D058: drop).** MEGAHIT's own graph (rebuilt
    exactly), amino-acid usage, protein-hit identity and Metabuli labels raise the supervised
    separation of Oral real's leftover contamination from 0.746 to at most 0.804; graph
    completion and cleaning lose NC on Oral real and the cohort; selection has no room by truth.
20. **A recovery upgrade chosen by its ceiling (E076, D059, D060: keep for the taxonomy
    mode).** Default-mode recruiters fail Oral real's strain guard without labels; with
    Metabuli's own species labels, T-rec takes the taxonomy mode to 334 NC on the cohort
    (default 323) and 79 on Oral real (70). Short-fragment views raise MQ and Q, not NC
    (modify).
21. **Per-bin reassembly (E077, D061: an option; D062: fragment views join the default).**
    SPAdes rebuilds each finished bin from its own sample's reads: cohort 315 → 347 NC, six new
    people 213 → 233, Oral real purity +0.02 at equal NC, but 413 minutes of stage time against
    the binner's 123, so it ships as `reassemble: own` with two SPAdes rounds at 50x (43% of
    the SPAdes time on the probe; about 103–160 minutes projected on the cohort). It is a
    generic post-binning step. E076's fragment views were promoted by the owner's small-gains
    rule (D062): MQ and Q up in every paired run, NC +2 and +6, no time cost.
22. **The M3 milestone (E078, done 2026-12-29, D064).** Once, on the default, starting by 2027-01-06 at
    the latest: the gold-standard suite on the encoder (each card's halves' depth mapped first;
    742 is D046's reference, reported, D051), the taxonomy mode with T-rec (the cohort and
    Oral real), marine real (holdout) and the sealed test sets from a clean commit, against
    E052's references. About $10 stays reserved for it.
    *Redesigned (2026-12-28, D063):* a placement benchmark (E078). The sealed test sites
    Airways and Urogenital against E052's baselines and published numbers; six held-out real
    people against SemiBin2, VAMB and MetaBAT2 (COMEBin later, free); marine and GI gold
    standards (the encoder before and after); the taxonomy mode with reassembly against TaxVAMB
    on the cohort. About $9.
    *Result (E078):* v1 leads every tool run on every human set (sealed sites 152 and 163 NC
    against SemiBin2's 113 and 103; six people 223 against 165); marine and GI lose purity to
    the encoder (v1.1); the taxonomy mode with reassembly reaches 371 on the cohort; TaxVAMB and
    COMEBin need a GPU and move to a free addendum. About $9.

**How M3 runs.** As M2: the Mac and offline pools for the loop, Spot VM
jobs only to check a winner on the multi-split dev sites. A config is
promoted by AGENTS.md's rule. M3 ends with a milestone run on the test
sites at the next major version, against E052's references. The run also
classifies the test sites with Metabuli and runs the taxonomy mode there,
reported apart from the headline (D035).
