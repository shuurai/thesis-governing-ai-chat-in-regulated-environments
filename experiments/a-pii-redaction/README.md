# Experiment A — PII redaction effectiveness

**Status:** not started

| | |
|---|---|
| Hypothesis | H2 (Chapter 3) |
| Bar for "supported" | Structured identifiers with valid check digits: 100% recall plain, ≥ 95% adversarial (rules-only and hybrid). Names, addresses, health details: hybrid recall ≥ 15 points above rules-only. Hybrid precision on structured identifiers ≤ 2 points below rules-only. Also H4: on-device redaction model ≤ 25 MB. Set 2026-12-09; see Chapter 3, *Success criteria* |
| Dataset | Synthetic regulated-domain conversations (insurance / finance / healthcare) incl. adversarial cases: zero-width characters, cross-turn entity references, obfuscated identifiers |
| Languages | English, and each other language the chosen NER models support natively (Chinese only if a chosen model supports it). Rules are added per language; no model is trained |
| Baseline | Regex / checksum rules only |
| Proposed | Hybrid: rules + lightweight on-device NER |
| Metrics | Precision, recall, F1 per entity type; false-positive rate; latency p50/p95 on device |
| Reproduce | *[command]* |
