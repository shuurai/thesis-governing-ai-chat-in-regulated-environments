# Experiment B — Context assembly strategies

**Status:** not started

| | |
|---|---|
| Hypothesis | H1 (Chapter 3) |
| Bar for "supported" | Strategy (iii) task success ≥ full history − 5 points (lower 95% CI bound), at ≤ 50% of full history's token cost; zero conversational content in any backend store or log. Set 2026-12-09; see Chapter 3, *Success criteria* |
| Variants | (i) full history · (ii) recent turns only (no summary, no memory items) · (iii) recent turns + running summary + memory items (proposed) · (iv) no memory. See Chapter 6, *Context assembly* |
| Task | Multi-turn intent accuracy, factual consistency, response relevance |
| Non-retention check | Planted-marker test: unique marker strings in the test conversations, then search every backend store, log, trace and backup for them (Chapter 8) |
| Metrics | Task success rate, hallucination rate, response latency, token cost |
| Reproduce | *[command]* |
