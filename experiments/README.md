# Experiments

Code, synthetic data and results behind Chapter 10. Each experiment folder has a `run.py` (calls the models, writes `results/<date>-<commit>/`) and an `analyse.py` (rebuilds every table from those files without calling a model). The docstring at the top of each script states what it measures.

**Setup and the full plan:** [`docs/experiments-plan.md`](../docs/experiments-plan.md). Models are reached through DeepSeek directly or OpenRouter; keys and model choices go in `.env.local` (copy [`.env.example`](../.env.example); never commit it).

| Folder | Experiment | Research question |
|---|---|---|
| [`a-pii-redaction/`](a-pii-redaction/) | A — PII redaction effectiveness (regex vs. hybrid regex + on-device NER) | RQ2 |
| [`b-context-assembly/`](b-context-assembly/) | B — context assembly strategies | RQ1 |
| [`c-threshold-calibration/`](c-threshold-calibration/) | C — evaluator threshold calibration per risk tier (core) | RQ3 |
| [`d-latency/`](d-latency/) | D — end-to-end latency on iOS and Android | RQ4 |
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

Each command writes a log to `experiments/runs/logs/` (gitignored); `experiments/runs/logs/LAST` holds the newest one. Results go to `experiments/<x>/results/<date>-<commit>/`. Model responses are cached in `experiments/runs/cache/`, so a re-run never pays twice; `EXPERIMENT_MAX_COST_USD` stops a run when the estimated spend reaches it. `EXP_FAKE=1` replaces the models with an offline stand-in for smoke tests; its output is never a result.

## Rules for this public folder

1. **Synthetic data only.** No real customer, patient or employee data, and nothing derived from production conversations — not even "anonymised".
2. Record the model, version, prompt and parameters of every run; a result without them cannot be cited.
3. Commit the code and summarised results (CSV/JSON tables used in the thesis). Raw run dumps go in `runs/` (gitignored).
4. Note the commit hash next to any number copied into a chapter.
