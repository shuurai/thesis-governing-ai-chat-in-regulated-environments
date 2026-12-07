# Abstract {.unnumbered #sec:abstract}

**[YOU WRITE]** Rewrite the draft below in your own voice. Until then it is shown in a guide box, so it never counts as finished text.

::: guide
**Draft abstract (AI-assisted starting point, not final text)**

The rapid adoption of large language model (LLM) chat interfaces within customer-facing applications in insurance, finance, and healthcare has exposed a fundamental architectural tension: conversational context improves response quality and user experience, yet regulated sectors prohibit the unrestricted server-side retention of customer data from which that context is derived. Existing chatbot patterns predominantly assume cloud-hosted memory and centralized state management — designs that are incompatible with data residency requirements, the right to be forgotten, and audit obligations under frameworks such as GDPR, HIPAA, and local insurance regulations. This thesis proposes and evaluates an edge-first compliance architecture for regulated conversational AI, in which conversation history, contextual memory, and PII redaction pipelines reside exclusively on the user's device, while the backend remains stateless for conversational content and retains only append-only, hash-based audit events. The architecture is demonstrated through its application to CareVoice, an insurance super-app incorporating policy services and a conversational concierge, with comparative discussion of banking and hospital settings. A hybrid on-device PII redactor — combining deterministic rule-based detection with a lightweight quantized NER model — enforces data boundary controls at the point of egress, ensuring that sensitive entities (PII, PHI, financial data) are tokenized before any request leaves the device. Output governance is addressed through a risk-tiered evaluator framework, in which separate models validate responses against source documents and policy rules. Crucially, this thesis examines the threshold dilemma: requiring a 100% deterministic pass mark collapses generative flexibility and negates the value of LLM-based interaction, yet lower thresholds introduce compliance risk. Through controlled experiments on synthetic regulated-domain conversations — measuring PII detection effectiveness, context assembly strategies, end-to-end latency on mobile hardware, and evaluator pass thresholds across three risk tiers — this work identifies the knee point where safety violations are bounded at an acceptable level without sacrificing conversational naturalness. The results demonstrate that edge-hosted memory, stateless backend inference, and auditable policy gates constitute a viable, reusable pattern for deploying generative AI chat in high-risk regulated environments.
:::

::: guide
**What the final abstract must cover**

- *Problem statement:* regulated sectors cannot adopt generic cloud chatbot patterns because of data residency, privacy and audit requirements.
- *Core proposal:* edge-hosted conversational state + stateless backend inference + auditable policy gates, instead of server-side chat history.
- *Research questions* (3–4 bullets; formalised in Chapter \ref{sec:problem}):
  1. Where should conversational memory and context reside to satisfy regulatory constraints?
  2. How can PII/PHI/financial data boundaries be enforced at the inference boundary?
  3. How can evaluation pipelines measure safety without collapsing generative flexibility?
- *Methodology:* architecture design, prototype implementation, empirical evaluation, case study (The CareVoice Limited: CareVoiceOS Next and PATH; banking and hospital as comparative sketches).
- *Key contribution:* a reusable compliance-by-design framework for regulated conversational AI.
- **Do not claim results** ("the results demonstrate…") until Chapter \ref{sec:experiments} has data.

**Title options**

1. Governing AI Chat in Regulated Environments: Edge-First Memory, Privacy Boundaries and Deterministic Safety for Insurance, Finance and Healthcare *(recommended, currently in `metadata.yaml`)*
2. Governing AI Chat in Regulated Environments: Architectural Patterns for Compliant Conversational AI in High-Risk Sectors
3. Governing AI Chat in Regulated Environments: Balancing Generative Fluency and Regulatory Risk via On-Device State and Auditable Guardrails
:::
