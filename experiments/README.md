# Experiments

Code, synthetic data and results behind Chapter 10. Each experiment folder holds its own README with hypothesis, procedure and how to reproduce.

**Setup and the full plan:** [`docs/experiments-plan.md`](../docs/experiments-plan.md). Models are reached through DeepSeek directly or OpenRouter; keys and model choices go in `.env.local` (copy [`.env.example`](../.env.example); never commit it).

| Folder | Experiment | Research question |
|---|---|---|
| [`a-pii-redaction/`](a-pii-redaction/) | A — PII redaction effectiveness (regex vs. hybrid regex + on-device NER) | RQ2 |
| [`b-context-assembly/`](b-context-assembly/) | B — context assembly strategies | RQ1 |
| [`c-threshold-calibration/`](c-threshold-calibration/) | C — evaluator threshold calibration per risk tier (core) | RQ3 |
| [`d-latency/`](d-latency/) | D — end-to-end latency on iOS and Android | RQ4 |
| [`e-tool-boundary/`](e-tool-boundary/) | E — tool use and the data boundary (model-executed tools vs device-side system actions) | RQ2 (H2b) |
| [`data/`](data/) | Shared synthetic datasets and annotation guidelines | — |

## Rules for this public folder

1. **Synthetic data only.** No real customer, patient or employee data, and nothing derived from production conversations — not even "anonymised".
2. Record the model, version, prompt and parameters of every run; a result without them cannot be cited.
3. Commit the code and summarised results (CSV/JSON tables used in the thesis). Raw run dumps go in `runs/` (gitignored).
4. Note the commit hash next to any number copied into a chapter.
