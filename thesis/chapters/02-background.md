# Background and Related Work {#sec:background}

**[YOU WRITE]**

## Regulatory landscape {#sec:bg-regulation}

**[YOU WRITE]** **[DATA / SOURCE NEEDED]**

::: guide
- Data localisation requirements; prohibition of unrestricted customer data retention.
- Right to be forgotten [@gdpr2016, Art. 17], audit trail obligations, human-in-the-loop requirements for high-risk decisions (cf. the EU AI Act [@euaiact2024]).
- Hong Kong: the Digital Policy Office's Generative AI Technical and Application Guideline [@hkdpo-genai2025], which sets out governance principles and practical advice for generative AI developers, service providers and users.
- Sector specifics: insurance (policy data, claims), finance (transaction data), healthcare (PHI [@hipaa-privacy]).
- Cite primary texts: GDPR, HIPAA, the applicable local insurance authority guidelines for the jurisdictions you discuss.
:::

## Existing conversational AI architectures {#sec:bg-architectures}

**[YOU WRITE]**

::: guide
- Cloud-native chatbot pattern (server-side history, vector memory).
- Edge-only / on-device LLM pattern.
- Hybrid patterns.
- Critique: why cloud-native fails compliance; why pure on-device lacks enterprise tooling.
:::

## Privacy-preserving NLP techniques {#sec:bg-privacy-nlp}

**[YOU WRITE]** **[DATA / SOURCE NEEDED]**

::: guide
- PII detection: rule-based, NER, hybrid approaches.
- De-identification, tokenisation, differential privacy, federated learning.
- On-device ML inference: Core ML [@coreml], NNAPI / LiteRT [@litert], ONNX Runtime [@onnxruntime].
- Open-source tools to reference: Presidio [@presidio], Rampart, Desert Ant Redact, newmean-ai PII models, Langfuse [@langfuse], LangGraph [@langgraph]. Verify each tool's licence and current status before citing.
:::

## Evaluation of LLM safety and reliability {#sec:bg-evaluation}

**[YOU WRITE]**

::: guide
- LLM-as-judge, rule-based evaluators, human evaluation.
- The tension: 100% deterministic pass criteria destroy generative utility.
- **This is the core theoretical tension of the thesis** — set it up here, resolve it in Chapter \ref{sec:output-governance}.
:::
