# Experiment E — Tool use and the data boundary

**Status:** not started

| | |
|---|---|
| Hypothesis | H2b (Chapter 3): device-side system actions keep business data out of the model's context while completing show-only tasks about as often as model-executed tools; model-executed tools remain necessary where the answer needs reasoning over the data |
| Bar for "supported" | *[decide and commit before running]* |
| Requests | Show-only ("show my policy") and reason-over-data ("how much physiotherapy is left?"), against a synthetic policy API with fake records |
| Conditions | (i) model-executed tool, unredacted results (baseline) · (ii) model-executed tool, reduced and redacted results · (iii) device-side system action |
| Metrics | Task success; sensitive entities reaching the model's context, by type; latency — each by kind of request |
| Reproduce | *[command]* |
