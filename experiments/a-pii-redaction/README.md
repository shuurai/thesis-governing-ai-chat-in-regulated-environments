# Experiment A — PII redaction effectiveness

**Status:** not started

| | |
|---|---|
| Hypothesis | H2 (Chapter 3) |
| Bar for "supported" | Structured identifiers with valid check digits: 100% recall plain, ≥ 95% adversarial (rules-only and hybrid). Names, addresses, health details: hybrid recall ≥ 15 points above rules-only. Hybrid precision on structured identifiers ≤ 2 points below rules-only. Also H4: on-device redaction model ≤ 25 MB. Set 2026-12-09; see Chapter 3, *Success criteria* |
| Dataset | Synthetic regulated-domain conversations (insurance / finance / healthcare) incl. adversarial cases: zero-width characters, cross-turn entity references, obfuscated identifiers |
| Languages | English only; language support is out of scope |
| Baseline | Regex / checksum rules only |
| Proposed | Hybrid: rules + lightweight on-device NER |
| Metrics | Precision, recall, F1 per entity type; false-positive rate; latency p50/p95 on device |
| Reproduce | *[command]* |
