# PII Governance at the Inference Boundary {#sec:pii}

**[YOU WRITE]**

## Why redaction cannot rely on cloud-side preprocessing {#sec:pii-why-edge}

**[YOU WRITE]**

## Hybrid detection pipeline {#sec:pii-pipeline}

**[YOU WRITE]**

::: guide
Deterministic regex / checksum layer (e.g. Luhn, IBAN mod-97, national ID check digits) + lightweight on-device NER. Explain which entity classes each layer is responsible for, and why rules remain the explainable layer next to a black-box model.
:::

## Tokenisation strategy {#sec:pii-tokenisation}

**[YOU WRITE]**

::: guide
Reversible surrogate tokens for in-session LLM understanding (e.g. `[PERSON_1]`, restored on the device from a session vault); irreversible hashing for audit logs.
:::

## Limitations and defence in depth {#sec:pii-limits}

**[YOU WRITE]** **[DATA / SOURCE NEEDED]**

::: guide
- Detection is never perfect: layered defence, not perfection (device redaction → gateway second scan → leak counting).
- On-device NER constraints: model size, latency, language coverage, iOS/Android runtime limitations (Core ML [@coreml], NNAPI/LiteRT [@litert], ONNX Runtime [@onnxruntime]).
- Name the open-source PII tools evaluated or referenced, with licence.
:::
