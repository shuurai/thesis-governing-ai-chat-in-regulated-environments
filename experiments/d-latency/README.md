# Experiment D — End-to-end latency and feasibility

**Status:** not started

| | |
|---|---|
| Hypothesis | H4 (Chapter 3) |
| Bar for "supported" | On-device stages (redaction, context assembly, restoring surrogates) p95 ≤ 150 ms in total and ≤ 10% of median end-to-end latency, on mid-range iOS and Android; on-device models ≤ 25 MB. Set 2026-12-09; see Chapter 3, *Success criteria* |
| Measured | On-device redaction + context assembly + network + LLM inference |
| Devices | *[iOS model / OS]*, *[Android model / OS]* — name runtime (Core ML, LiteRT, ONNX Runtime) and model size |
| Metrics | p50 / p95 per stage and end-to-end |
| Reproduce | *[command]* |
