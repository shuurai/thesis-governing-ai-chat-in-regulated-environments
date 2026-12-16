# Experiment A — PII redaction effectiveness

**Status:** run on 10 December 2026. Results in `results/20261210-155558-6a99b0e/`: H2 supported; follow-up check in `../a2-robustness/`. Reported in Chapter 10; the table below is the plan as written before the run.

| | |
|---|---|
| Hypothesis | H2 (Chapter 3) |
| Bar for "supported" | Structured identifiers with valid check digits: 100% recall plain, ≥ 95% adversarial (rules-only and hybrid). Names, addresses, health details: hybrid recall ≥ 15 points above rules-only. Hybrid precision on structured identifiers ≤ 2 points below rules-only. Also H4: on-device redaction model ≤ 25 MB. Set 2026-12-09; see Chapter 3, *Success criteria* |
| Dataset | Synthetic regulated-domain conversations (insurance / finance / healthcare) incl. adversarial cases: zero-width characters, cross-turn entity references, obfuscated identifiers |
| Languages | English only; language support is out of scope |
| Baseline | Regex / checksum rules only |
| Proposed | Hybrid: rules + lightweight on-device NER |
| Metrics | Precision, recall, F1 per entity type; false-positive rate; latency p50/p95 on device |
| Reproduce | `experiments/exp.sh a` (after `experiments/exp.sh setup` and `data`) |
