# Proposed Architecture: Edge-First Compliant Chat Framework {#sec:architecture}

**[YOU WRITE]**

<!-- Insert your own diagram when it exists:
![Edge ↔ Backend ↔ LLM data flow.](thesis/figures/architecture.pdf){#fig:architecture width=100%}
-->

::: guide
**Diagram:** you draw the architecture diagram yourself (Edge ↔ Backend ↔ LLM data flow) and save it in `thesis/figures/`.
:::

## Core principles {#sec:arch-principles}

**[YOU WRITE]**

::: guide
- Conversation history and memory live exclusively on the device edge, in encrypted local storage.
- The backend remains stateless for conversational content; it only exposes business tools (policy lookup, claims API, knowledge base) and writes append-only audit events.
- The PII redactor sits at edge egress, not in the cloud.
- The LLM acts as a stateless inference engine; it receives context assembled on the device.
- The audit chain is separated from chat content: the backend stores who / when / which tool / version hashes, never raw dialogue.
:::

## Components {#sec:arch-components}

**[YOU WRITE]**

::: guide
- *On-device:* encrypted local DB, context builder, PII redactor (hybrid regex + lightweight NER), token vault, session manager.
- *Device-side action handler* (from T5, Section \ref{sec:problem-dilemma}): receives a *system action* proposed by the model (e.g. show policy `[POLICY_1]`), resolves the surrogate from the token vault, calls the business API as the customer, and renders the result in a prebuilt screen. The data never enters the model's context.
- *Tool gateway* for model-executed tools: resolves arguments only where the real value may be, and redacts or reduces tool results before they reach the model. Decide which requests use which pattern, and say how that links to the risk tiers.
- *Edge gateway:* authentication, secondary PII scan, policy enforcement point (optionally OPA [@opa]).
- *Backend services:* tool registry, business APIs, audit log (WORM).
- *LLM inference:* zero-data-retention endpoint.
- *Observability:* Langfuse [@langfuse] traces with masked payloads and short retention.
:::

## Case context {#sec:arch-case}

**[YOU WRITE]**

::: guide
How a customer-facing insurance concierge built on CareVoiceOS Next and PATH (The CareVoice Limited) maps onto this architecture; finance and hospital as comparative scenarios. Naming is permitted; keep to architecture and principles, not internal identifiers — see `AUTHORSHIP.md`, *Confidentiality*.
:::
