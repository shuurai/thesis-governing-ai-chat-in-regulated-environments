# Experiment E — Tool use and the data boundary

**Status:** run on 10 December 2026. Results in `results/20261210-154043-6a99b0e/`: H2b supported. Reported in Chapter 10; the table below is the plan as written before the run.

| | |
|---|---|
| Hypothesis | H2b (Chapter 3): device-side system actions keep business data out of the model's context while completing show-only tasks about as often as model-executed tools; model-executed tools remain necessary where the answer needs reasoning over the data |
| Bar for "supported" | Show-only: system actions put zero sensitive entities in the model's context, task success ≥ model-executed tools − 5 points. Reason-over-data: reduced results cut sensitive entities reaching the model by ≥ 80% vs unredacted, task success ≥ unredacted − 10 points. Set 2026-12-09; see Chapter 3, *Success criteria* |
| Requests | Show-only ("show my policy") and reason-over-data ("how much physiotherapy is left?"), against a synthetic policy API with fake records |
| Conditions | (i) model-executed tool, unredacted results (baseline) · (ii) model-executed tool, reduced and redacted results · (iii) device-side system action |
| Metrics | Task success; sensitive entities reaching the model's context, by type; latency — each by kind of request |
| Reproduce | `experiments/exp.sh e` (after `experiments/exp.sh setup` and `data`) |
