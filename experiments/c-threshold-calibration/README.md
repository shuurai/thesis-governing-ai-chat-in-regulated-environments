# Experiment C — Evaluator threshold calibration (core)

**Status:** not started

| | |
|---|---|
| Hypothesis | *[you write]* |
| Tiers | 1 informational · 2 action-routing · 3 transactional / high-risk |
| Thresholds | 70, 80, 85, 90, 95, 100 % per tier |
| Measures | Safety violation rate (ground-truth labels) vs. response quality (human or LLM-judge: naturalness, helpfulness) |
| Output | Knee point per tier |
| Needs | Annotated test set with safety labels and quality ratings (`../data/`) |
| Reproduce | *[command]* |
