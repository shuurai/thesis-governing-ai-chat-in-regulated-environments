# Experiment A — PII redaction effectiveness

**Status:** not started

| | |
|---|---|
| Hypothesis | *[you write]* |
| Dataset | Synthetic regulated-domain conversations (insurance / finance / healthcare) incl. adversarial cases: zero-width characters, cross-turn entity references, obfuscated identifiers |
| Baseline | Regex / checksum rules only |
| Proposed | Hybrid: rules + lightweight on-device NER |
| Metrics | Precision, recall, F1 per entity type; false-positive rate; latency p50/p95 on device |
| Reproduce | *[command]* |
