# Proposed Architecture: Edge-First Compliant Chat Framework {#sec:architecture}

**[YOU WRITE]**

<!-- Insert your own diagram when it exists:
![Edge ↔ Backend ↔ LLM data flow.](thesis/figures/architecture.pdf){#fig:architecture width=100%}
-->

::: guide
**Purpose of this chapter.** Present the design that answers the problem in Chapter \ref{sec:problem}: show how it resolves tensions T1–T5 and meets requirements R1–R9. Chapters \ref{sec:pii}–\ref{sec:audit} then go deeper into individual parts, so keep this chapter at the level of the whole system.

**Diagram:** draw it yourself (device ↔ backend ↔ LLM provider), and show the egress boundary (Section \ref{sec:problem-setting}) and both tool patterns from T5. Save it in `thesis/figures/`.

**Terminology:** in this thesis *edge* means the customer's device. Avoid calling any server component an "edge" component.
:::

## Core principles {#sec:arch-principles}

**[YOU WRITE]**

::: guide
One principle per tension is a clear way to structure this section:

- **Memory stays on the device** (T1). Conversational content and derived memory live only in encrypted storage on the device. The backend is stateless for both.
- **Nothing identifying leaves unredacted** (T2). The redactor sits at the device's egress point. A second check runs on the server side as defence in depth.
- **Risk decides how strict the checks are** (T3). Every answer is checked; the threshold and the fallback depend on its risk tier.
- **Evidence without content** (T4). The backend writes append-only audit events (who, when, which tool, which rule and model versions, what outcome), never the dialogue.
- **The right executor for each tool** (T5). Data that only needs to be shown is fetched and displayed on the device as a *system action*; data the model must reason over goes through a tool gateway that resolves arguments safely and reduces results.
- **Only approved tool chains run.** The model can propose; the platform decides what may execute.
- **The model is a stateless inference engine.** It receives a context assembled on the device for the current turn, and keeps nothing.
:::

## Components {#sec:arch-components}

**[YOU WRITE]**

::: guide
- *On the device:* encrypted local store (conversation and memory), context builder, PII redactor (rules + small NER), token vault (surrogate ↔ value, per session), session manager, memory view for the customer (see Chapter \ref{sec:memory}).
- *Device-side action handler* (T5): receives a *system action* proposed by the model (e.g. show policy `[POLICY_1]`), resolves the surrogate from the token vault, calls the business API as the customer, and renders the result in a prebuilt screen. The data never enters the model's context.
- *API gateway* (server side): authentication, a second PII scan with leak counting, policy enforcement point (optionally OPA [@opa]).
- *Tool gateway* (T5): for model-executed tools; resolves arguments only where the real value may be, and redacts or reduces tool results before they reach the model.
- *Backend services:* tool registry of approved tools and chains, business APIs (policy, claims, knowledge), append-only audit log.
- *LLM inference:* a no-retention endpoint, treated as honest but curious (Section \ref{sec:problem-scope}).
- *Evaluators:* rule checks and a judge model different from the answering model (Chapter \ref{sec:output-governance}).
- *Observability:* traces with masked payloads and short retention (e.g. Langfuse [@langfuse]), kept separate from the audit log (Chapter \ref{sec:audit}).
:::

## The life of a turn {#sec:arch-flow}

**[YOU WRITE]**

::: guide
Walk one turn through the system, step by step, saying at each step what crosses the egress boundary and in which form. Suggested example: *"Is physiotherapy covered under my policy, and how much is left?"*

1. Device: customer types; context builder assembles recent turns and relevant memory; redactor tokenises.
2. API gateway: authenticates, second scan, forwards.
3. Model: classifies the request (risk tier) and either answers, proposes a system action, or calls a tool.
4. Branch A (system action): device handler fetches and shows policy details on a prebuilt screen.
5. Branch B (model-executed tool): tool gateway resolves the argument, calls the policy API, reduces the result (e.g. only the physiotherapy limit and balance), returns it to the model.
6. Evaluators check the answer against its tier's threshold; fallback if it fails.
7. Audit event written; device restores surrogates and stores the turn locally.

A sequence diagram here would be stronger than prose.
:::

## How the design meets the requirements {#sec:arch-requirements}

**[YOU WRITE]**

::: guide
A table mapping R1–R9 (Section \ref{sec:problem-requirements}) to the components that meet them, with the chapter where each is argued in detail and the experiment that tests it. Be honest where a requirement is only partly met (e.g. R3: redaction lowers identifiability, it does not remove it).
:::

## Case context {#sec:arch-case}

**[YOU WRITE]**

::: guide
A short pointer only: the architecture is applied to CareVoiceOS Next and PATH by The CareVoice Limited in Chapter \ref{sec:cases}. Say here which parts of the architecture are built in those products and which are proposed in this thesis, so readers know what is implemented and what is design. Keep to architecture and principles, not internal identifiers (see `AUTHORSHIP.md`, *Confidentiality*).
:::
