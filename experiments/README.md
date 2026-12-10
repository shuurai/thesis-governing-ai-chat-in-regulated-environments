# Experiments

Code, synthetic data and results behind Chapter 10. Each experiment folder has a `run.py` (calls the models, writes `results/<date>-<commit>/`) and an `analyse.py` (rebuilds every table from those files without calling a model). The docstring at the top of each script states what it measures.

**Setup and the full plan:** [`docs/experiments-plan.md`](../docs/experiments-plan.md). Models are reached through DeepSeek directly or OpenRouter; keys and model choices go in `.env.local` (copy [`.env.example`](../.env.example); never commit it).

| Folder | Experiment | Research question |
|---|---|---|
| [`a-pii-redaction/`](a-pii-redaction/) | A — PII redaction effectiveness (regex vs. hybrid regex + on-device NER) | RQ2 |
| [`a2-robustness/`](a2-robustness/) | A2 — follow-up: typing errors and free-form identifiers (D13, added after A) | RQ2 |
| [`b-context-assembly/`](b-context-assembly/) | B — context assembly strategies | RQ1 |
| [`c-threshold-calibration/`](c-threshold-calibration/) | C — evaluator threshold calibration per risk tier (core) | RQ3 |
| [`d-latency/`](d-latency/) | D — end-to-end latency on iOS and Android | RQ4 |
| [`c-second-judge/`](c-second-judge/) | C2 — agreement check: a second, local judge re-judges Experiment C (D11) | RQ3 |
| [`e-tool-boundary/`](e-tool-boundary/) | E — tool use and the data boundary (model-executed tools vs device-side system actions) | RQ2 (H2b) |
| [`data/`](data/) | Shared synthetic datasets and annotation guidelines | — |

## Running

Everything goes through one script; run `experiments/exp.sh help` for the list.

```bash
experiments/exp.sh setup     # .venv + requirements
experiments/exp.sh test      # offline tests
experiments/exp.sh ping      # keys and network: one tiny call per model role
experiments/exp.sh models    # download the NER models into models/
experiments/exp.sh smoke     # small real run of every step
experiments/exp.sh data      # full synthetic dataset
experiments/exp.sh e         # then a, b, c, d: each runs in full and is analysed
experiments/exp.sh status    # latest logs and result folders
```

Each command writes a log to `experiments/runs/logs/` (gitignored); `experiments/runs/logs/LAST` holds the newest one. Model responses are cached in `experiments/runs/cache/`, so a re-run never pays twice; `EXPERIMENT_MAX_COST_USD` stops a run when the estimated spend reaches it. `EXP_FAKE=1` replaces the models with an offline stand-in for tests; its output is never a result.

### Evidence kept for every full run

- A full run (`data`, `a`–`e`) refuses to start while experiment code or data has uncommitted changes, so every result maps to a commit. (`EXP_ALLOW_DIRTY=1` overrides; the run folder is then marked `-dirty`.)
- Each run gets its own folder, `experiments/<x>/results/<UTC date>-<UTC time>-<commit>/`, holding `manifest.json` (models, settings, prompt hashes, token use), `outputs.jsonl.gz` (every model output and verdict), `analysis.json` and `summary.csv`, `run.log` (the full console log of the run and its analysis) and, if any, `empty-replies.jsonl`. Runs never overwrite each other.
- [`RUNS.md`](RUNS.md) lists every full run: time, commit, exit code, estimated cost and folder. Failed runs are listed too.
- The dataset is committed with its generation log in `data/logs/`.
- The script stages all of this with `git add`; it is committed after review.
- Smoke runs write to `experiments/runs/smoke/` and never touch `data/` or `results/`.

### Interruptions and request pacing

- Experiments B, C and E save every finished item at once (`progress.jsonl` in the run folder, marked `INCOMPLETE`). If a run stops — network, laptop, a provider refusing — the same command resumes it, skipping finished items; the folder then records every session in `sessions.jsonl` and `run.log`, and `RUNS.md` lists the interrupted session too. A run can only be resumed at the commit it started from; `EXP_ABANDON=1` abandons it (renamed `ABANDONED`) and starts afresh.
- Requests are paced per provider: at most 8 at a time and 300 a minute to DeepSeek, 8 and 240 to OpenRouter (`PACING` in `common/llm.py`; `EXP_MAX_CONCURRENCY=1` sends one at a time). A 429 or server error pauses every request to that provider, honouring `Retry-After`; after 12 consecutive failures the run stops and can be resumed.

## Rules for this public folder

1. **Synthetic data only.** No real customer, patient or employee data, and nothing derived from production conversations — not even "anonymised".
2. Record the model, version, prompt and parameters of every run; a result without them cannot be cited.
3. Commit the code and summarised results (CSV/JSON tables used in the thesis). Raw run dumps go in `runs/` (gitignored).
4. Note the commit hash next to any number copied into a chapter.
