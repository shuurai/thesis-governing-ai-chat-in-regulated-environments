# Abstract {.unnumbered #sec:abstract}

::: guide
**Abstract**

Enterprises have been trying to improve customer's digital experience and value perception by large language model (LLM) powered features in their offerings. The most common tackle of adoption that affects how a customer engages is to add a chat interface within customer-facing applications in insurance, finance, and healthcare. This adoption is often parked under strategic mandates such as GenAI or just AI. Such exercises have exposed a fundamental architectural tension: conversational context improves response quality and user experience, yet regulated sectors prohibit the unrestricted server-side retention of customer data from which that context is derived. 

Existing chatbot patterns predominantly assume cloud-hosted memory and state management managed in graph based or no sql storage. Such design patterns are generally incompatible with data residency requirements, the right to be forgotten, and audit obligations under frameworks such as GDPR, HIPAA, and local insurance regulations. There are cost heavy approaches by bounding a complete agentic runtime (openclaw style) inside a VM or box dedicated for each customer but the cost and architectural complexity becomes a much larger overhead than the risks introduced especially when value perceived are vague at day one. This is another one of AI adoption's painpoint that it is hard to gunrantee the ROI in terms of customer value and/or monetary value. 

This thesis proposes and evaluates an edge-first compliance architecture for regulated conversational AI, in which conversation history, contextual memory, reside on the user's device. PII redaction mechanisms are designed in multiple layers that works both on the user's device, as well as at individual steps on the execution flow across the server end. The backend remains stateless only for conversational content and retains only append-only, hash-based audit events. The architecture is demonstrated through its application inside CareVoiceOS Next, an insurance leaned experience and navigation platform incorporating open market standardization of services including the conversational concierge (as a service). The solution raises as part of this thesis, a comparative discussion of banking and hospital settings. A hybrid on-device PII redactor:

1. combining deterministic rule-based detection with a lightweight quantized NER model 
2. enforces data boundary controls at the point of egress, ensuring that sensitive entities (PII, PHI, financial data) are tokenized before any request leaves the device. 

Output governance is addressed through a risk-tiered evaluator framework, validate concierge (LLM) responses against deterministic rules validation and semantic evaluation for explainability using a different LLM than the primary concierge model. 

Crucially, this thesis examines the threshold dilemma: requiring a 100% deterministic pass mark collapses generative flexibility and negates the perceived customer value of LLM-based interaction, yet lower thresholds introduce compliance risk (such as a coverage value being incorrect due to hallucination or purely mathematical inaccuracy model output). Through controlled experiments on synthetic conversations (for different domains), measuring PII detection effectiveness, context assembly strategies, end-to-end latency on mobile hardware, and evaluator pass thresholds across three risk tiers, work in this thesis therefore tries to identify the knee point where safety violations are bounded at an acceptable level without sacrificing conversational naturalness. 

The results demonstrate that edge-hosted memory, stateless backend inference, and auditable policy gates constitute a viable, reusable pattern for deploying generative AI chat in high-risk regulated environments.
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
