#!/usr/bin/env bash
# E078, the M3 milestone, on the C3D VM (BINNER_VM=c3d scripts/gcp.sh run --spot ...).
# E077's vm-e077v.sh with its own output folder and the milestone's steps.
#
# Usage: bash vm-e078.sh BUDGET_MIN STEP [STEP ...]
# Steps run in order; a finished step (its result in the bucket) is fetched or skipped, not
# repeated, and a failing step does not stop the others:
#   ds:ID             switch the dataset of the steps that follow
#   halves:SITE       every sample's mirrored reads (binner/reads/SITE/) mapped once with
#                     `binner depth sample --halves`: the card's depth-sam.tsv.gz (made here if the
#                     bucket has none, else compared with it) and halves.tsv.gz -> the bucket
#   aemb:SITE         strobealign --aemb whole-contig depth per sample, merged -> depth-aemb.tsv
#                     (VAMB, TaxVAMB and MetaBAT2, as E052)
#   split:SITE        SemiBin2's split-contig depth (strobealign --aemb -R 6 on halves, as E070)
#   checkm2db         CheckM2's database from the bucket (E070's copy), then its own test
#   run:CONFIG:LABEL  `binbench run` (truth or CheckM2 as the card says); a test card with
#                     --milestone "$E078_MILESTONE"; the card's sam depth when its depth is another
#                     table; a reassemble config with the reads table, a taxonomy config with the
#                     card's taxa file
#   base:TOOL:LABEL   `binbench baseline`, then `binbench eval` as LABEL (SemiBin2 also
#                     LABEL-prerecluster)
#   reads:SITE        the dataset's reads to $BINNER_DATA/reads/ and a reads table (reassembly)
#   rmreads           delete the dataset's local reads
#   pre:LABEL:NEW     LABEL's bins-assembled.tsv (the binning before reassembly) scored as NEW
# Every result goes to binner/runs/E078/ (runs/LABEL/, halves/, aemb/, jobs/JOB/), with the run
# log and the test ledger after every step.
set -uo pipefail
BUDGET_MIN="${1:?usage: vm-e078.sh BUDGET_MIN STEP [STEP ...]}"; shift
D="${BINNER_DATA:?}"; B="${BINNER_BUCKET:?}"; OUT="$B/binner/runs/E078"
DS=prjna820119-megahit-n6; DSB="$B/binner/datasets/$DS"
JOB="${BINNER_JOB_ID:-local}"
# (No apostrophe inside ${...:-...}: bash 5 reads it as an open quote; bash 3.2 does not.)
MILESTONE="M3 milestone (E078): the default (D062, configs/default.yaml) on the sealed test sites, against the E052 baselines"
[ -n "${E078_MILESTONE:-}" ] && MILESTONE="$E078_MILESTONE"
mkdir -p "$D/logs" "$D/work"
W="$D/work"
START=$(date +%s)
stamp() { date -u +%FT%TZ; }
left() { echo $(( BUDGET_MIN - ($(date +%s) - START) / 60 )); }
exists() { gcloud storage ls "$1" > /dev/null 2>&1; }
get() { gcloud storage cp "$1" "$2" > /dev/null 2>&1; }
put() { gcloud storage cp "$1" "$2" > /dev/null 2>&1; }

echo "[$(stamp)] E078 job $JOB on $(hostname) at commit $(git rev-parse --short HEAD): $*"
T=$(nproc)
echo "threads $T; $(free -g | awk 'NR==2 {print $2 " GB"}'); budget $BUDGET_MIN min"
( while sleep 60; do
    echo "$(stamp) mem_used_mb=$(free -m | awk 'NR==2 {print $3}') disk_used=$(df -h "$D" | awk 'NR==2 {print $3}')"
  done ) > "$D/logs/memory.log" &
SAMPLER=$!
trap 'kill $SAMPLER 2> /dev/null' EXIT
pixi install --frozen -e default > /dev/null || { echo "FAIL: pixi install default"; exit 2; }
PY="$PWD/.pixi/envs/default/bin/python"; BD="$PWD/.pixi/envs/default/bin/binner"
RES="$D/results"; RUNS="$D/runs"
mkdir -p "$RES" "$RUNS/cache"
export BINNER_RESULTS="$RES" BINNER_RUNS="$RUNS" NUMBA_CACHE_DIR="$D/numba"
[ -s "$RES/runs.jsonl" ] || cp results/runs.jsonl "$RES/runs.jsonl"
[ -s "$RES/test-ledger.jsonl" ] || cp results/test-ledger.jsonl "$RES/test-ledger.jsonl"
LEDGER0=$(wc -l < "$RES/test-ledger.jsonl")
# The stage cache (markers, encoder trainings with per-epoch checkpoints) survives a Spot
# reclaim: earlier experiments' marker tables first (same contigs, same panel), then E078's own
# cache, copied back every 3 minutes and after every step.
CACHE_DIR=$("$PY" -c 'from binbench.datasets import cache_dir; print(cache_dir())')
mkdir -p "$CACHE_DIR"
for c in E065/cache E072/cache E076/cache E077/cache-val E077/cache-new E077/cache-oral; do
  gcloud storage rsync -r -x '^(?!markers-).*' "$B/binner/runs/$c" "$CACHE_DIR" > /dev/null 2>&1
done
gcloud storage rsync -r "$OUT/cache" "$CACHE_DIR" > /dev/null 2>&1
echo "[$(stamp)] cache restored: $(ls "$CACHE_DIR" | grep -c '^encoder-') encoder files, $(ls "$CACHE_DIR" | grep -c '^markers-') marker tables"
sync_cache() { gcloud storage rsync -r -x '.*\.tmp.*' "$CACHE_DIR" "$OUT/cache" > /dev/null 2>&1; }
( while sleep 180; do sync_cache; done ) &
SYNCER=$!
trap 'kill $SAMPLER $SYNCER 2> /dev/null' EXIT

card() {  # KEY: role | depth (the card's depth file) | truth (yes/no) | file:<key>
  "$PY" - "$DS" "$1" <<'PY'
import sys
from binbench.datasets import load_registry
ds = load_registry()[sys.argv[1]]
key = sys.argv[2]
if key == "role":
    print(ds.role)
elif key == "depth":
    print(ds.files.get("depth", ""))
elif key == "truth":
    print("yes" if "truth" in ds.files else "no")
elif key.startswith("file:"):
    print(ds.files[key[5:]])
PY
}

run_id_of() { "$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["run_id"])' "$D/logs/$1.jsonl"; }

dataset() {  # the dataset's files (paths below its folder), from the bucket into $D/$DS/
  local f
  for f in "$@"; do
    mkdir -p "$(dirname "$D/$DS/$f")"
    [ -s "$D/$DS/$f" ] || get "$DSB/$f" "$D/$DS/$f" || { echo "no $DSB/$f"; return 1; }
  done
}

samples_of() {  # SITE: the dataset's samples, from its sam depth header or the mirrored reads
  local site=$1
  if exists "$DSB/depth-sam.tsv.gz"; then
    dataset depth-sam.tsv.gz || return 1
    # The header in Python: `gzip -dc | head -1` fails under pipefail (gzip gets SIGPIPE),
    # which stopped job 20261228t062714z-e078-new6 after its first run.
    "$PY" -c 'import gzip, sys
cols = gzip.open(sys.argv[1], "rt").readline().rstrip("\n").split("\t")[1:]
print(" ".join(c for c in cols if not c.endswith("_asm_em")))' "$D/$DS/depth-sam.tsv.gz"
  else
    gcloud storage ls "$B/binner/reads/$site/*.fq.gz" | sed 's#.*/##; s/_[12]\.fq\.gz$//; s/\.fq\.gz$//' \
      | sort -u | tr '\n' ' '
  fi
}

reads_of() {  # SITE SAMPLE: the sample's read files in $W (a trimmed pair, or CAMI's interleaved file)
  local site=$1 s=$2 r
  if exists "$B/binner/reads/$site/${s}_1.fq.gz"; then
    for r in 1 2; do
      [ -s "$W/${s}_$r.fq.gz" ] || get "$B/binner/reads/$site/${s}_$r.fq.gz" "$W/" \
        || get "$B/binner/reads/$site/${s}_$r.fq.gz" "$W/" || return 1
    done
    echo "$W/${s}_1.fq.gz $W/${s}_2.fq.gz"
  else  # copied first: streaming CAMI's file broke once (job e072-val2)
    [ -s "$W/$s.fq.gz" ] || get "$B/binner/reads/$site/$s.fq.gz" "$W/" || get "$B/binner/reads/$site/$s.fq.gz" "$W/" \
      || { echo "no reads for $s" >&2; return 1; }
    echo "-p $W/$s.fq.gz"
  fi
}

index_ref() {  # FASTA [extra strobealign args]: an index for --use-index
  local fa=$1; shift
  local t0=$(date +%s)
  "$SB" -t "$T" -i -r 150 "$@" "$fa" > "$D/logs/index-$DS-$(basename "$fa").log" 2>&1 || return 1
  echo "[$(stamp)] index $(basename "$fa"): $(( $(date +%s) - t0 )) s"
}

need_sb() { pixi install --frozen -e prep > /dev/null || return 1; SB="$PWD/.pixi/envs/prep/bin/strobealign"; }

halves() {  # SITE: map every sample once: the sam depth and the encoder's halves (D039, E072)
  local site=$1 s t0 samples depth_files="" half_files="" r src have_sam=no
  if exists "$DSB/halves.tsv.gz" && exists "$DSB/depth-sam.tsv.gz"; then
    echo "[$(stamp)] halves $DS: in the bucket"; return 0
  fi
  exists "$DSB/depth-sam.tsv.gz" && have_sam=yes
  need_sb || return 1
  samples=$(samples_of "$site") || return 1
  [ -n "$samples" ] || { echo "halves $DS: no samples"; return 1; }
  echo "[$(stamp)] halves $DS: samples $samples (card sam depth in the bucket: $have_sam)"
  dataset contigs.fna.gz || return 1
  gzip -dc "$D/$DS/contigs.fna.gz" > "$W/ref.fa" || return 1
  index_ref "$W/ref.fa" || return 1
  mkdir -p "$W/h"
  for s in $samples; do
    if exists "$OUT/halves/$DS/$s.json"; then
      get "$OUT/halves/$DS/$s.depth.tsv.gz" "$W/h/" && get "$OUT/halves/$DS/$s.halves.tsv.gz" "$W/h/" || return 1
    else
      t0=$(date +%s)
      r=$(reads_of "$site" "$s") || return 1
      "$SB" -t "$T" --use-index -r 150 -U -N -1 --st 1.0 -M 200 "$W/ref.fa" $r 2> "$W/h/$s.map.log" \
        | "$BD" depth sample --name "$s" --separator C --halves --out-prefix "$W/h/$s" --threads 4 \
        > "$W/h/$s.depth.log" 2>&1
      src=("${PIPESTATUS[@]}")
      rm -f $(echo "$r" | sed 's/-p //')
      echo "[$(stamp)] halves $s: pipe ${src[*]} after $(( $(date +%s) - t0 )) s"
      [ "$(echo "${src[*]}" | tr -d ' 0')" = "" ] || { tail -n 5 "$W/h/$s.map.log" "$W/h/$s.depth.log"; return 1; }
      for f in depth.tsv.gz halves.tsv.gz json; do put "$W/h/$s.$f" "$OUT/halves/$DS/" || return 1; done
    fi
    depth_files="$depth_files $W/h/$s.depth.tsv.gz"; half_files="$half_files $W/h/$s.halves.tsv.gz"
  done
  "$BD" depth merge --out "$W/depth-$DS.tsv.gz" $depth_files || return 1
  "$BD" depth merge --halves --out "$D/$DS/halves.tsv.gz" $half_files || return 1
  if [ "$have_sam" = yes ]; then  # report only: the card's depth stays as it is
    "$PY" - "$D/$DS/depth-sam.tsv.gz" "$W/depth-$DS.tsv.gz" <<'PY' || return 1
import json, sys
import numpy as np
from binner.io import read_depth
card, new = (read_depth(p) for p in sys.argv[1:3])
if card.contigs != new.contigs or card.samples != new.samples:
    print(json.dumps({"depth_layout_differs_from_card": True}))
    sys.exit(0)
diff = np.abs(card.values - new.values)
print(json.dumps({"depth_max_abs_diff_vs_card": float(diff.max()),
                  "depth_rows_differing": int((diff.max(axis=1) > 1e-6).sum()), "rows": len(new.contigs)}))
PY
  else
    cp "$W/depth-$DS.tsv.gz" "$D/$DS/depth-sam.tsv.gz" && put "$D/$DS/depth-sam.tsv.gz" "$DSB/depth-sam.tsv.gz" || return 1
    echo "depth-sam.tsv.gz written for $DS: $(sha256sum "$D/$DS/depth-sam.tsv.gz" | cut -c1-64)"
  fi
  put "$D/$DS/halves.tsv.gz" "$DSB/halves.tsv.gz" || return 1
  echo "halves.tsv.gz for $DS: $(sha256sum "$D/$DS/halves.tsv.gz" | cut -c1-64)"
  rm -f "$W/ref.fa" "$W"/ref.fa.*
}

aemb() {  # SITE: strobealign --aemb whole-contig depth per sample (VAMB's documented route)
  local site=$1 s t0 samples r cols=()
  if exists "$DSB/depth-aemb.tsv"; then echo "[$(stamp)] aemb $DS: in the bucket"; return 0; fi
  need_sb || return 1
  samples=$(samples_of "$site") || return 1
  dataset contigs.fna.gz || return 1
  gzip -dc "$D/$DS/contigs.fna.gz" > "$W/ref.fa" || return 1
  index_ref "$W/ref.fa" || return 1
  mkdir -p "$W/aemb"
  for s in $samples; do
    if exists "$OUT/aemb/$DS/$s.tsv.gz"; then
      get "$OUT/aemb/$DS/$s.tsv.gz" "$W/aemb/" || return 1
    else
      t0=$(date +%s)
      r=$(reads_of "$site" "$s") || return 1
      "$SB" -t "$T" --use-index -r 150 --aemb "$W/ref.fa" $r 2> "$W/aemb/$s.log" | gzip > "$W/aemb/$s.tsv.gz"
      src=("${PIPESTATUS[@]}")
      rm -f $(echo "$r" | sed 's/-p //')
      echo "[$(stamp)] aemb $s: ${src[*]} after $(( $(date +%s) - t0 )) s"
      [ "${src[*]}" = "0 0" ] || { tail -n 5 "$W/aemb/$s.log"; return 1; }
      put "$W/aemb/$s.tsv.gz" "$OUT/aemb/$DS/" || return 1
    fi
    cols+=("$s=$W/aemb/$s.tsv.gz")
  done
  "$PY" - "$D/$DS/contigs.fna.gz" "$D/$DS/depth-aemb.tsv" "${cols[@]}" <<'PY' || return 1
import gzip, sys
from pathlib import Path
from binbench.prepare import merge_depth
names = []
with gzip.open(sys.argv[1], "rt") as fh:
    names = [line[1:].split()[0] for line in fh if line.startswith(">")]
cols = []
for spec in sys.argv[3:]:
    label, path = spec.split("=", 1)
    plain = Path(path).with_suffix("")  # merge_depth reads plain text
    with gzip.open(path, "rb") as src, open(plain, "wb") as dst:
        dst.write(src.read())
    cols.append((label, plain))
print(merge_depth(names, cols, Path(sys.argv[2])))
PY
  put "$D/$DS/depth-aemb.tsv" "$DSB/depth-aemb.tsv" || return 1
  echo "depth-aemb.tsv for $DS: $(sha256sum "$D/$DS/depth-aemb.tsv" | cut -c1-64)"
  rm -f "$W/ref.fa" "$W"/ref.fa.* "$W"/aemb/*.tsv
}

split_depth() {  # SITE: SemiBin2's split-contig depth (E047, E070): halves, strobealign --aemb -R 6
  local site=$1 s t0 samples r
  if exists "$DSB/split_depth/done"; then echo "[$(stamp)] split depth $DS: in the bucket"; return 0; fi
  need_sb || return 1
  samples=$(samples_of "$site") || return 1
  dataset contigs.fna.gz || return 1
  "$PY" -c 'import sys; from pathlib import Path; from binbench.prepare import split_contigs
split_contigs(Path(sys.argv[1]), Path(sys.argv[2]))' "$D/$DS/contigs.fna.gz" "$W/split.fa" || return 1
  index_ref "$W/split.fa" || return 1
  mkdir -p "$W/split_depth" "$D/$DS/split_depth"
  for s in $samples; do
    if exists "$DSB/split_depth/$s.tsv.gz"; then continue; fi
    t0=$(date +%s)
    r=$(reads_of "$site" "$s") || return 1
    "$SB" -t "$T" --use-index -r 150 -R 6 --aemb "$W/split.fa" $r 2> "$D/logs/split-$s.log" \
      | gzip > "$W/split_depth/$s.tsv.gz"
    src=("${PIPESTATUS[@]}")
    rm -f $(echo "$r" | sed 's/-p //')
    echo "[$(stamp)] split depth $s: ${src[*]} after $(( $(date +%s) - t0 )) s"
    [ "${src[*]}" = "0 0" ] || return 1
    put "$W/split_depth/$s.tsv.gz" "$DSB/split_depth/" || return 1
  done
  echo done > "$W/split_depth/done"; put "$W/split_depth/done" "$DSB/split_depth/" || return 1
  rm -f "$W/split.fa" "$W"/split.fa.*
}

reads_step() {  # SITE: the dataset's samples' reads to $D/reads/$DS/ and a reads table
  local site=$1 s r dir="$D/reads/$DS" table="$D/reads/$DS.tsv" samples
  mkdir -p "$dir"
  samples=$(samples_of "$site") || return 1
  : > "$table.partial"
  for s in $samples; do
    if exists "$B/binner/reads/$site/${s}_1.fq.gz"; then
      for r in 1 2; do
        [ -s "$dir/${s}_$r.fq.gz" ] || get "$B/binner/reads/$site/${s}_$r.fq.gz" "$dir/" \
          || get "$B/binner/reads/$site/${s}_$r.fq.gz" "$dir/" || return 1
      done
      printf '%s\t%s\t%s\n' "$s" "$dir/${s}_1.fq.gz" "$dir/${s}_2.fq.gz" >> "$table.partial"
    else
      [ -s "$dir/$s.fq.gz" ] || get "$B/binner/reads/$site/$s.fq.gz" "$dir/" \
        || get "$B/binner/reads/$site/$s.fq.gz" "$dir/" || { echo "no reads for $s"; return 1; }
      printf '%s\t%s\n' "$s" "$dir/$s.fq.gz" >> "$table.partial"
    fi
  done
  mv "$table.partial" "$table"
  echo "reads $DS: $(wc -l < "$table") samples, $(du -sh "$dir" | cut -f1)"
}

rmreads() { rm -rf "$D/reads/$DS" "$D/reads/$DS.tsv"; echo "removed the reads of $DS"; }

refs() {
  [ -s "$D/refs.done" ] && return 0
  get "$B/binner/refs/semibin2-marker.hmm" "$D/" && pixi run binbench refs --from "$D/semibin2-marker.hmm" \
    > /dev/null && touch "$D/refs.done"
}

checkm2db() {  # E070's copy of CheckM2's database (Zenodo 14897628, v3), then CheckM2's own test
  local dir="$D/checkm2db" f
  pixi install --frozen -e checkm2 > /dev/null || return 1
  mkdir -p "$dir"
  f=$(gcloud storage ls "$B/binner/refs/checkm2/*.dmnd" 2> /dev/null | head -1)
  [ -n "$f" ] || { echo "no CheckM2 database in the bucket"; return 1; }
  [ -s "$dir/$(basename "$f")" ] || get "$f" "$dir/" || return 1
  CHECKM2DB="$dir/$(basename "$f")"; export CHECKM2DB
  echo "CheckM2 database: $CHECKM2DB, md5 $(md5sum "$CHECKM2DB" | cut -c1-32)"
  pixi run --frozen -e checkm2 checkm2 testrun --threads "$T" --database_path "$CHECKM2DB" \
    > "$D/logs/checkm2-testrun.log" 2>&1 || { tail -n 20 "$D/logs/checkm2-testrun.log"; return 1; }
  tail -n 3 "$D/logs/checkm2-testrun.log"
}

need_checkm2() {
  [ -n "${CHECKM2DB:-}" ] && [ -s "$CHECKM2DB" ] && return 0
  checkm2db > /dev/null || { echo "no CheckM2 database"; return 1; }
}

scorer() {  # the card's evaluator's inputs: truth, or CheckM2
  if [ "$(card truth)" = yes ]; then dataset truth.tsv; else need_checkm2; fi
}

summary() {  # LABEL: one line from the run-log record
  "$PY" -c 'import json, sys; r = json.load(open(sys.argv[1])); m = r["metrics"]; s = r.get("binner_stats") or {}
sec = s.get("seconds") or {}; mem = s.get("memory") or {}
print(sys.argv[2], r["run_id"], "NC", m["nc"], "MQ", m["mq"], "Q", m.get("quality_sum"), "purity",
      m.get("bp_weighted_purity"), "bins", m.get("bins_scored"), "binner_min", round(sum(sec.values()) / 60, 1),
      "milestone" if r.get("milestone") else "")' "$D/logs/$1.jsonl" "$1"
}

log_run() {  # LABEL: its last run-log line and run folder -> binner/runs/E078/runs/LABEL/
  local label=$1 dest="$OUT/runs/$1" line="$D/logs/$1.jsonl" run_id
  "$PY" -c '
import json, sys
rows = [json.loads(x) for x in open(sys.argv[1])]
rows = [r for r in rows if r.get("label") == sys.argv[2] and r.get("dataset") == sys.argv[3]]
print(json.dumps(rows[-1], sort_keys=True))' "$RES/runs.jsonl" "$label" "$DS" > "$line" || return 1
  run_id=$(run_id_of "$label")
  if [ -s "$RUNS/$run_id/binner/embedding.npz" ]; then
    put "$RUNS/$run_id/binner/embedding.npz" "$OUT/emb/$label.npz" || return 1
    rm -f "$RUNS/$run_id/binner/embedding.npz"
  fi
  [ -d "$RUNS/$run_id" ] && { gcloud storage cp -r "$RUNS/$run_id" "$dest/" > /dev/null 2>&1 || return 1; }
  put "$line" "$dest/run.jsonl" || return 1
  summary "$label"
}

fetch_run() {  # LABEL: a logged run from the bucket into the run log
  local label=$1 dest="$OUT/runs/$1" run_id
  exists "$dest/run.jsonl" || return 1
  get "$dest/run.jsonl" "$D/logs/$label.jsonl" || return 1
  run_id=$(run_id_of "$label")
  grep -q "$run_id" "$RES/runs.jsonl" || cat "$D/logs/$label.jsonl" >> "$RES/runs.jsonl"
  echo "fetched $label ($run_id)"
}

run_v0() {  # CONFIG LABEL
  local config=$1 label=$2 before extra=() role
  if fetch_run "$label"; then return 0; fi
  role=$(card role) || return 1
  dataset contigs.fna.gz depth-sam.tsv.gz && refs && scorer || return 1
  if grep -q '^features: encoder' "configs/$config.yaml"; then dataset halves.tsv.gz || return 1; fi
  # D039's sam depth is the product's depth; a card whose depth is another table (E047's aemb
  # depth, which the baselines read) gets it as an override, logged with its sha256.
  [ "$(card depth)" = depth-sam.tsv.gz ] || extra+=(--depth "$D/$DS/depth-sam.tsv.gz")
  [ "$role" = test ] && extra+=(--milestone "$MILESTONE")
  if grep -q '^reassemble: own' "configs/$config.yaml"; then
    [ -s "$D/reads/$DS.tsv" ] || { echo "no reads table for $DS: run the reads step"; return 1; }
    extra+=(--reads "$D/reads/$DS.tsv")
  fi
  if grep -q '^taxonomy_' "configs/$config.yaml"; then dataset "$(card file:taxonomy)" || return 1; fi
  echo "run $label on $DS ($role): ${extra[*]}"
  before=$(wc -l < "$RES/runs.jsonl")
  timeout "$(( $(left) - 5 ))m" pixi run binbench run --dataset "$DS" --config "configs/$config.yaml" \
    --label "$label" --threads "$T" "${extra[@]}" > "$D/logs/run-$label.log" 2>&1 \
    || { tail -n 20 "$D/logs/run-$label.log"; return 1; }
  [ "$(wc -l < "$RES/runs.jsonl")" -gt "$before" ] || return 1
  log_run "$label"
}

eval_bins() {  # BINS LABEL [binbench eval args]: score a binning and log it as LABEL
  local bins=$1 label=$2 before rid; shift 2
  if exists "$OUT/runs/$label/run.jsonl"; then
    get "$OUT/runs/$label/run.jsonl" "$D/logs/$label.jsonl" && echo "fetched $label"; return 0
  fi
  before=$(wc -l < "$RES/runs.jsonl")
  timeout "$(( $(left) - 5 ))m" pixi run binbench eval --dataset "$DS" --bins "$bins" --label "$label" \
    --threads "$T" "$@" > "$D/logs/eval-$label.log" 2>&1 || { tail -n 20 "$D/logs/eval-$label.log"; return 1; }
  [ "$(wc -l < "$RES/runs.jsonl")" -gt "$before" ] || return 1
  tail -n 1 "$RES/runs.jsonl" > "$D/logs/$label.jsonl"
  rid=$(run_id_of "$label") || return 1
  put "$D/logs/$label.jsonl" "$OUT/runs/$label/run.jsonl" || return 1
  put "$bins" "$OUT/runs/$label/bins.tsv" || return 1
  if [ -s "$RUNS/$rid/metrics.json" ]; then put "$RUNS/$rid/metrics.json" "$OUT/runs/$label/metrics.json"; fi
  summary "$label"
}

base() {  # TOOL LABEL: a published binner at its defaults, then scored
  local tool=$1 label=$2 out="$D/out/$1" args=() kind env=$1
  if exists "$OUT/runs/$label/run.jsonl"; then
    get "$OUT/runs/$label/run.jsonl" "$D/logs/$label.jsonl" && echo "fetched $label"; return 0
  fi
  dataset contigs.fna.gz depth-sam.tsv.gz && scorer || return 1
  case "$tool" in
    vamb|metabat2|taxvamb) dataset depth-aemb.tsv || return 1; args+=(--depth "$D/$DS/depth-aemb.tsv") ;;
  esac
  if [ "$tool" = taxvamb ]; then
    env=vamb
    dataset "$(card file:taxonomy_classifications)" || return 1
    args+=(--taxonomy "$D/$DS/$(card file:taxonomy_classifications)")
  fi
  if [ "$tool" = semibin2 ]; then
    mkdir -p "$D/$DS/split_depth"
    gcloud storage cp "$DSB/split_depth/*.tsv.gz" "$D/$DS/split_depth/" > /dev/null 2>&1 || return 1
  fi
  pixi install --frozen -e "$env" > /dev/null || return 1
  rm -rf "$out"
  timeout "$(( $(left) - 20 ))m" pixi run binbench baseline --tool "$tool" --dataset "$DS" --out "$out" \
    --threads "$T" "${args[@]}" > "$D/logs/baseline-$tool.log" 2>&1 \
    || { tail -n 20 "$D/logs/baseline-$tool.log" "$out/tool.log" 2> /dev/null; return 1; }
  put "$out/baseline.json" "$OUT/runs/$label/baseline.json"
  put "$out/tool.log" "$OUT/runs/$label/tool.log"
  "$PY" -c 'import json,sys; r=json.load(open(sys.argv[1])); print(r["tool"], r["version"], "wall_min", round(r["wall_seconds"]/60, 1), "peak_rss_gb", r["peak_rss_gb"], r["binnings"])' "$out/baseline.json"
  for kind in "" _prerecluster; do
    [ -s "$out/bins$kind.tsv" ] || continue
    eval_bins "$out/bins$kind.tsv" "$label${kind//_/-}" --tool-meta "$out/baseline.json" || return 1
  done
}

pre_eval() {  # LABEL NEW: LABEL's bins-assembled.tsv (before reassembly), scored as run NEW
  local label=$1 new=$2 run_id dir
  [ -s "$D/logs/$label.jsonl" ] || fetch_run "$label" || { echo "pre: no run $label"; return 1; }
  dataset contigs.fna.gz && scorer || return 1
  run_id=$(run_id_of "$label"); dir="$RUNS/$run_id/binner"
  if [ ! -s "$dir/bins-assembled.tsv" ]; then  # a fetched run: its folder from the bucket
    mkdir -p "$dir"; get "$OUT/runs/$label/$run_id/binner/bins-assembled.tsv" "$dir/" \
      || { echo "pre: no bins-assembled.tsv for $label"; return 1; }
  fi
  eval_bins "$dir/bins-assembled.tsv" "$new"
}

status=0
n=0
for step in "$@"; do
  IFS=: read -r kind a b <<< "$step"
  echo "[$(stamp)] step $step ($(left) min left)"
  [ "$(left)" -gt 10 ] || { echo "no time left for $step"; status=1; continue; }
  t0=$(date +%s)
  case "$kind" in
    ds) DS=$a; DSB="$B/binner/datasets/$DS"; echo "dataset $DS ($(card role))" ;;
    halves) halves "$a" ;;
    aemb) aemb "$a" ;;
    split) split_depth "$a" ;;
    checkm2db) checkm2db ;;
    run) run_v0 "$a" "$b" ;;
    base) base "$a" "$b" ;;
    reads) reads_step "$a" ;;
    rmreads) rmreads ;;
    pre) pre_eval "$a" "$b" ;;
    *) echo "unknown step $step"; false ;;
  esac
  rc=$?
  echo "[$(stamp)] step $step exit $rc after $(( $(date +%s) - t0 )) s; $(tail -n 1 "$D/logs/memory.log" 2> /dev/null)"
  [ "$rc" -eq 0 ] || status=1
  sync_cache
  # The VM's service account can create objects but not overwrite them (docs/cloud.md), so
  # every step writes its copies under new names.
  n=$((n + 1))
  put "$RES/runs.jsonl" "$OUT/jobs/$JOB/step$n/runs.jsonl"
  if [ "$(wc -l < "$RES/test-ledger.jsonl")" -gt "$LEDGER0" ]; then
    put "$RES/test-ledger.jsonl" "$OUT/jobs/$JOB/step$n/test-ledger.jsonl"
  fi
  for f in "$D"/logs/*.log; do put "$f" "$OUT/jobs/$JOB/step$n/" > /dev/null 2>&1; done
done
exit $status
