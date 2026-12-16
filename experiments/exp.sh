#!/usr/bin/env bash
# One entry point for the experiments. Run from anywhere:
#   experiments/exp.sh <command>
# Every command writes a log to experiments/runs/logs/<time>-<command>.log
# (gitignored) and records its path in experiments/runs/logs/LAST.
#
# Evidence: a full run (data, a-e) refuses to start on uncommitted experiment
# code (EXP_ALLOW_DIRTY=1 overrides; the run is then marked -dirty). Each run
# writes its own folder experiments/<x>/results/<UTC date-time>-<commit>/ with
# manifest, outputs, analysis and run.log (the full console log), adds a line
# to experiments/RUNS.md, and stages both with git add for review and commit.
# Smoke runs write to experiments/runs/smoke/ (gitignored) and never touch
# experiments/data or results/.
#
# Resume: b, c and e save each finished item as they go. If a run stops
# (network, laptop, provider refusing), its folder stays marked INCOMPLETE and
# the same command resumes it, skipping finished items (same commit only;
# EXP_ABANDON=1 abandons it). Requests are paced per provider (see
# experiments/common/llm.py PACING; EXP_MAX_CONCURRENCY=1 for one at a time).
#
# Commands, in the usual order:
#   setup        create .venv (with uv if installed) and install experiments/requirements.txt
#   test         offline tests (no model calls)
#   ping         one tiny call per model role: checks keys and network
#   models       download the two NER models into models/ (Hugging Face)
#   smoke        small real run of every step (about 1-2 USD): data, A, E, B, C, D
#   data         generate the full synthetic dataset
#   a | b | c | d | e      run one experiment in full, then analyse it
#   a2-data      free-form identifier messages for check A2 (about 0.10 USD)
#   a2           check A2: typing errors and free-form identifiers (follow-up to A)
#   c2           second judge (MODEL_JUDGE2, e.g. local Qwen3) on the latest C run
#   co           omission check (D15): conditions.yaml on C's answers; no model calls
#   c2-smoke     second judge on 30 items of the latest smoke C run
#   analyse <x>  re-run the analysis of experiment x on its latest results
#   status       latest logs and result folders
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
LOGS="$ROOT/experiments/runs/logs"
mkdir -p "$LOGS"
PY="$ROOT/.venv/bin/python"
MODELS=(models/newmean-pii-small models/rampart)

need_venv() { [ -x "$PY" ] || { echo "Run: experiments/exp.sh setup"; exit 1; }; }

run() {  # run <name> <command...>: tee output to a log
  local name="$1"; shift
  local log="$LOGS/$(date +%Y%m%d-%H%M%S)-$name.log"
  echo "$log" > "$LOGS/LAST"
  {
    echo "# $name  $(date -u +%Y-%m-%dT%H:%M:%SZ)  commit $(git rev-parse --short HEAD)$([ -z "$(code_changes)" ] || echo -dirty)"
    echo "# $*"
  } > "$log"
  set +e
  "$@" 2>&1 | tee -a "$log"
  local rc=${PIPESTATUS[0]}
  set -e
  echo "# exit $rc" >> "$log"
  echo "# finished $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$log"
  echo "log: ${log#$ROOT/}"
  return "$rc"
}

latest() { ls -td "experiments/$1"/results/*/ 2>/dev/null | head -1 || true; }

code_changes() {  # uncommitted changes to experiment code, data or Chapter 3 (recorded evidence excluded)
  git status --porcelain -- experiments thesis/chapters/03-problem-statement.md \
    ':!experiments/*/results/**' ':!experiments/*/failed-runs/**' ':!experiments/runs/**' ':!experiments/RUNS.md' \
    | grep -v '__pycache__' || true
}

check_clean() {  # refuse a full run on uncommitted experiment code or data
  local dirty
  dirty="$(code_changes)"
  if [ -n "$dirty" ] && [ "${EXP_ALLOW_DIRTY:-}" != "1" ]; then
    echo "Uncommitted changes in experiment code or data; commit them first so the run can be traced:"
    echo "$dirty"
    echo "(EXP_ALLOW_DIRTY=1 runs anyway; the run is then marked -dirty)"
    exit 1
  fi
}

exit_of() { grep '^# exit ' "$1" | tail -1 | sed 's/# exit //'; }

record() {  # record <experiment-folder> <run-dir-file> <log>...: keep logs with the results, index the run
  local f="$1" dirfile="$2"; shift 2
  local dir=""
  [ -s "$dirfile" ] && dir="$(cat "$dirfile")" && dir="${dir#$ROOT/}"
  if [ -z "$dir" ] || [ ! -d "$dir" ]; then
    # the run failed before creating its folder: keep its log under the experiment and still index it
    local keep="experiments/$f/failed-runs"
    mkdir -p "$keep"
    for l in "$@"; do cp "$l" "$keep/"; done
    index "$f" "$keep/$(basename "$1")" "$(exit_of "$1")"
    git add "$keep" experiments/RUNS.md
    echo "run failed before writing results; log kept in $keep/ and listed in experiments/RUNS.md"
    return 0
  fi
  for l in "$@"; do cat "$l" >> "$dir/run.log"; done
  if [ -f "$LOGS/empty-replies.jsonl" ]; then
    # only replies logged since this session started belong to this run
    "$PY" -c '
import sys, json, time
since = float(sys.argv[2])
with open(sys.argv[3], "a") as f:
    for line in open(sys.argv[1]):
        try:
            t = time.mktime(time.strptime(json.loads(line)["time"], "%Y-%m-%dT%H:%M:%S"))
        except Exception:
            continue
        if t >= since:
            f.write(line)' "$LOGS/empty-replies.jsonl" "${EXP_SESSION_START:-0}" "$dir/empty-replies.jsonl" \
      && mv "$LOGS/empty-replies.jsonl" "$LOGS/empty-replies.$(date +%s).done"
    [ -s "$dir/empty-replies.jsonl" ] || rm -f "$dir/empty-replies.jsonl"
  fi
  if [ -f "$dir/INCOMPLETE" ]; then
    index "$f" "$dir" "$(exit_of "$1") (incomplete)"
    git add experiments/RUNS.md
    echo "run incomplete: progress kept in $dir; run the same command again to resume"
  else
    index "$f" "$dir" "$(exit_of "$1")"
    git add "$dir" experiments/RUNS.md
    echo "recorded: $dir (staged with git add)"
  fi
}

index() {  # index <experiment> <folder> <exit>: one line per full run in experiments/RUNS.md
  local cost
  cost="$("$PY" -c '
import json, sys, pathlib
p = pathlib.Path(sys.argv[1]) / "manifest.json"
u = json.loads(p.read_text()).get("usage", {}) if p.exists() else {}
print("%.2f" % sum(v.get("cost_usd", 0) for v in u.values()) if u else "-")' "$2" 2>/dev/null || echo "?")"
  [ -f experiments/RUNS.md ] || printf '%s\n\n%s\n%s\n' "# Full experiment runs" \
    "| UTC time | Run | Commit | Exit | Est. cost (USD) | Folder |" "|---|---|---|---|---|---|" > experiments/RUNS.md
  printf '| %s | %s | %s | %s | %s | [%s](%s) |\n' "$(date -u +%Y-%m-%dT%H:%MZ)" "$1" "$(git rev-parse --short HEAD)" \
    "$3" "$cost" "$(basename "$2")" "$(rel="${2#$ROOT/}"; echo "${rel#experiments/}")" >> experiments/RUNS.md
}

full() {  # full <letter> <command...>: clean check, run (or resume), analyse, record
  local x="$1"; shift
  local f runlog alog="" rc=0 dirfile
  f="$(folder "$x")"
  check_clean
  export EXP_SESSION_START="$(date +%s)"
  dirfile="$LOGS/run-dir-$x"; rm -f "$dirfile"
  export EXP_RUN_DIR_OUT="$dirfile"
  run "$x" "$@" || rc=$?
  unset EXP_RUN_DIR_OUT
  runlog="$(cat "$LOGS/LAST")"
  if [ "$rc" = 0 ] && [ -f "experiments/$f/analyse.py" ]; then
    analyse "$x" "$(cat "$dirfile" 2>/dev/null)" || true
    alog="$(cat "$LOGS/LAST")"
  fi
  record "$f" "$dirfile" "$runlog" ${alog:+"$alog"}
  [ "$rc" = 3 ] && echo "To resume: experiments/exp.sh $x"
  return "$rc"
}

folder() {
  case "$1" in
    a) echo a-pii-redaction ;; b) echo b-context-assembly ;; c) echo c-threshold-calibration ;;
    d) echo d-latency ;; e) echo e-tool-boundary ;; c2) echo c-second-judge ;; a2) echo a2-robustness ;; co) echo c-omission-check ;; *) echo "unknown experiment $1" >&2; exit 1 ;;
  esac
}

analyse() {  # analyse <letter> [folder]
  local f; f="$(folder "$1")"
  local dir="${2:-}"; [ -n "$dir" ] || dir="$(latest "$f")"
  [ -n "$dir" ] || { echo "no results for $f"; exit 1; }
  [ -f "experiments/$f/analyse.py" ] && run "analyse-$1" "$PY" "experiments/$f/analyse.py" "$dir"
  return 0
}

models_present() { for m in "${MODELS[@]}"; do [ -d "$m" ] || return 1; done; }
model_args() { models_present && printf -- "--models %s" "${MODELS[*]}" || true; }

cmd="${1:-help}"; shift || true
case "$cmd" in
  setup)
    if command -v uv >/dev/null; then
      # uv downloads a suitable Python if the machine lacks one
      [ -x .venv/bin/python ] && .venv/bin/python -c 'import sys; assert sys.version_info >= (3, 10)' 2>/dev/null \
        || run setup-venv uv venv --python 3.12 --clear .venv
      run setup uv pip install --python .venv/bin/python -q -r experiments/requirements.txt
    else
      python3 -c 'import sys; assert sys.version_info >= (3, 10)' 2>/dev/null \
        || { echo "Python 3.10+ needed: install uv (https://docs.astral.sh/uv/) or a newer python3"; exit 1; }
      [ -d .venv ] || python3 -m venv .venv
      run setup "$ROOT/.venv/bin/pip" install -q -r experiments/requirements.txt
    fi
    "$PY" --version
    ;;
  test)   need_venv; run test "$PY" -m pytest experiments -q ;;
  ping)   need_venv; run ping "$PY" -m experiments.common.ping ;;
  models)
    need_venv
    run models "$PY" -c '
from huggingface_hub import snapshot_download
for repo, folder in [("newmean-ai/pii-small", "models/newmean-pii-small"),
                     ("nationaldesignstudio/rampart", "models/rampart")]:
    p = snapshot_download(repo, local_dir=folder,
                          allow_patterns=["*.json", "*.txt", "*.md", "onnx/model_q4.onnx", "LICENSE", "NOTICE"])
    print("downloaded", repo, "->", p)
'
    run models-list bash -c 'find models -type f -not -path "*/.cache/*" -exec ls -l {} \; | awk "{print \$5, \$9}"'
    run models-check "$PY" -c '
from pathlib import Path
from experiments.common.ner import OnnxNer
for m in ["models/newmean-pii-small", "models/rampart"]:
    n = OnnxNer(Path(m), Path(m).name)
    print(n.name, n.onnx_path.name, round(n.size_mb, 2), "MB", "inputs", sorted(n.inputs))
    print("  labels -> classes:", n.mapping)
    print("  sample:", [(s.label, "Chan Tai Man lives at 12 Lotus Street, Sha Tin, phone 9123 4567"[s.start:s.end])
                       for s in n.detect("Chan Tai Man lives at 12 Lotus Street, Sha Tin, phone 9123 4567")])
'
    ;;
  smoke)
    need_venv
    export EXP_SMOKE=1 EXP_DATA_DIR=experiments/runs/smoke/data
    run smoke-data "$PY" -m experiments.data.generate --n 24 --per-topic 3 --b 2 --lengths 20 80
    run smoke-a "$PY" experiments/a-pii-redaction/run.py $(model_args)
    run smoke-e "$PY" experiments/e-tool-boundary/run.py --per-template 2 --runs 1
    run smoke-b "$PY" experiments/b-context-assembly/run.py --runs 1 --limit 4
    run smoke-c "$PY" experiments/c-threshold-calibration/run.py --runs 1 --limit 30
    run smoke-d "$PY" experiments/d-latency/run.py --n 50 --repeat 2 $(model_args)
    echo "Smoke run done: results in experiments/runs/smoke/ (not committed; experiments/data untouched)."
    ;;
  data)
    need_venv; check_clean
    started="$(date +%s)"
    run data "$PY" -m experiments.data.generate --n 400 --per-topic 50 --b 50 --lengths 20 40 80
    mkdir -p experiments/data/logs
    cp "$(cat "$LOGS/LAST")" "experiments/data/logs/$(basename "$(cat "$LOGS/LAST")")"
    index data experiments/data "$(exit_of "$(cat "$LOGS/LAST")")"
    git add experiments/data/*.jsonl experiments/data/generation-summary.json experiments/data/logs experiments/RUNS.md
    echo "data staged with git add; commit it before running experiments (full runs need a clean tree)"
    ;;
  a)      need_venv; models_present || { echo "NER models missing: experiments/exp.sh models"; exit 1; }
          full a "$PY" experiments/a-pii-redaction/run.py $(model_args) ;;
  b)      need_venv; full b "$PY" experiments/b-context-assembly/run.py --runs 3 ;;
  c)      need_venv; full c "$PY" experiments/c-threshold-calibration/run.py --runs 3 ;;
  d)      need_venv; full d "$PY" experiments/d-latency/run.py --n 500 --repeat 5 $(model_args) ;;
  e)      need_venv; full e "$PY" experiments/e-tool-boundary/run.py --per-template 25 --runs 3 ;;
  c2)     need_venv; full c2 "$PY" experiments/c-second-judge/run.py "$@" ;;
  co)     need_venv; full co "$PY" experiments/c-omission-check/run.py ;;
  a2-data)
    need_venv; check_clean
    run a2-data "$PY" experiments/a2-robustness/generate_freeform.py --n 240
    mkdir -p experiments/data/logs
    cp "$(cat "$LOGS/LAST")" "experiments/data/logs/$(basename "$(cat "$LOGS/LAST")")"
    index a2-data experiments/data "$(exit_of "$(cat "$LOGS/LAST")")"
    git add experiments/data/a2-freeform.jsonl experiments/data/a2-freeform-summary.json experiments/data/logs experiments/RUNS.md
    echo "free-form data staged with git add; commit it before running a2"
    ;;
  a2)     need_venv; models_present || { echo "NER models missing: experiments/exp.sh models"; exit 1; }
          full a2 "$PY" experiments/a2-robustness/run.py $(model_args) ;;
  c2-smoke)
    need_venv
    export EXP_SMOKE=1 EXP_DATA_DIR=experiments/runs/smoke/data
    run smoke-c2 "$PY" experiments/c-second-judge/run.py --limit 30 &&
      run smoke-c2-analyse "$PY" experiments/c-second-judge/analyse.py "$(ls -td experiments/runs/smoke/c-second-judge/*/ | head -1)"
    ;;
  analyse) need_venv; analyse "${1:?which experiment: a|b|c|e}" ;;
  status)
    echo "Latest logs:"; ls -t "$LOGS"/*.log 2>/dev/null | head -8 | sed "s|$ROOT/||"
    echo "Result folders:"; ls -td experiments/*/results/*/ 2>/dev/null | head -10
    ;;
  help|*)
    sed -n '2,17p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
    ;;
esac
