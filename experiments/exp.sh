#!/usr/bin/env bash
# One entry point for the experiments. Run from anywhere:
#   experiments/exp.sh <command>
# Every command writes a log to experiments/runs/logs/<time>-<command>.log
# (gitignored) and records its path in experiments/runs/logs/LAST.
#
# Commands, in the usual order:
#   setup        create .venv (with uv if installed) and install experiments/requirements.txt
#   test         offline tests (no model calls)
#   ping         one tiny call per model role: checks keys and network
#   models       download the two NER models into models/ (Hugging Face)
#   smoke        small real run of every step (about 1-2 USD): data, A, E, B, C, D
#   data         generate the full synthetic dataset
#   a | b | c | d | e      run one experiment in full, then analyse it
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
    echo "# $name  $(date -u +%Y-%m-%dT%H:%M:%SZ)  commit $(git rev-parse --short HEAD)$(git diff --quiet || echo -dirty)"
    echo "# $*"
  } > "$log"
  set +e
  "$@" 2>&1 | tee -a "$log"
  local rc=${PIPESTATUS[0]}
  set -e
  echo "# exit $rc" >> "$log"
  echo "log: ${log#$ROOT/}"
  return "$rc"
}

latest() { ls -td "experiments/$1"/results/*/ 2>/dev/null | head -1; }

folder() {
  case "$1" in
    a) echo a-pii-redaction ;; b) echo b-context-assembly ;; c) echo c-threshold-calibration ;;
    d) echo d-latency ;; e) echo e-tool-boundary ;; *) echo "unknown experiment $1" >&2; exit 1 ;;
  esac
}

analyse() {
  local f; f="$(folder "$1")"
  local dir; dir="$(latest "$f")"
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
    run smoke-data "$PY" -m experiments.data.generate --n 24 --per-topic 3 --b 2 --lengths 20 80
    run smoke-a "$PY" experiments/a-pii-redaction/run.py $(model_args)
    run smoke-e "$PY" experiments/e-tool-boundary/run.py --per-template 2 --runs 1
    run smoke-b "$PY" experiments/b-context-assembly/run.py --runs 1 --limit 4
    run smoke-c "$PY" experiments/c-threshold-calibration/run.py --runs 1 --limit 30
    run smoke-d "$PY" experiments/d-latency/run.py --n 50 --repeat 2 $(model_args)
    echo "Smoke run done. Results folders from this run will be overwritten by the full runs."
    ;;
  data)   need_venv; run data "$PY" -m experiments.data.generate --n 400 --per-topic 50 --b 50 --lengths 20 40 80 ;;
  a)      need_venv; models_present || echo "warning: NER models missing, running rules only (experiments/exp.sh models)"
          run a "$PY" experiments/a-pii-redaction/run.py $(model_args); analyse a ;;
  b)      need_venv; run b "$PY" experiments/b-context-assembly/run.py --runs 3; analyse b ;;
  c)      need_venv; run c "$PY" experiments/c-threshold-calibration/run.py --runs 3; analyse c ;;
  d)      need_venv; run d "$PY" experiments/d-latency/run.py --n 500 --repeat 5 $(model_args) ;;
  e)      need_venv; run e "$PY" experiments/e-tool-boundary/run.py --per-template 25 --runs 3; analyse e ;;
  analyse) need_venv; analyse "${1:?which experiment: a|b|c|e}" ;;
  status)
    echo "Latest logs:"; ls -t "$LOGS"/*.log 2>/dev/null | head -8 | sed "s|$ROOT/||"
    echo "Result folders:"; ls -td experiments/*/results/*/ 2>/dev/null | head -10
    ;;
  help|*)
    sed -n '2,17p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
    ;;
esac
