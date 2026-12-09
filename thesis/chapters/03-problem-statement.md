# Problem Statement and Research Questions {#sec:problem}

**[YOU WRITE]**

::: guide
**AI-assisted draft (2026-12-09), written from the author's Chapters 1 and 2. Rewrite each section in your own words, then delete these blocks.** The research question numbering (RQ1–RQ4) matches Chapter 1; keep it stable, because Chapters 4–10 refer to it.

**Draft: chapter opening**

Chapter \ref{sec:background} showed that each part of the problem has partial answers, but that no existing pattern combines them for regulated, customer-facing chat. This chapter states that problem precisely. Section \ref{sec:problem-setting} defines the setting and the kinds of data involved. Section \ref{sec:problem-dilemma} sets out the five tensions that make the problem hard. Section \ref{sec:problem-requirements} turns the regulatory constraints of Chapter \ref{sec:background} into requirements a solution must meet. Section \ref{sec:rq} states the research questions and hypotheses, and Section \ref{sec:problem-scope} sets out the assumptions and limits.
:::

## Setting and definitions {#sec:problem-setting}

**[YOU WRITE]**

::: guide
**Draft**

The setting is a customer-facing chat assistant inside a regulated organisation's mobile app, for example an insurer's. Five parties are involved: the **customer**, who owns the device and the conversation; the **device** running the app; the organisation's **backend**, which holds business systems such as policies and claims; an **LLM provider**, which runs inference and may be a third party; and the **regulator**, who may ask the organisation to show how data was handled.

A **turn** is one customer message and the assistant's reply. Four kinds of data arise around it, and the problem turns on keeping them apart:

| Kind of data | Examples | Who needs it, and for how long |
|---|---|---|
| Conversational content | The customer's messages, the assistant's replies | The customer, for as long as they want it; the model, only for the current turn |
| Derived memory | Summaries, extracted facts ("has a physiotherapy claim open"), preferences | The assistant, to give context in later turns |
| Business records | Policies, claims, payments | The organisation, under existing retention rules |
| Audit evidence | Which tool was called, which rules and model versions decided, what was allowed or refused | The organisation and the regulator, for the audit period |

The **egress boundary** is the point where data leaves the customer's device. Everything this thesis proposes is about what may cross that boundary, in which form, and what may be kept on the other side.
:::

## The central dilemma {#sec:problem-dilemma}

**[YOU WRITE]**

::: guide
**Draft**

The problem is not one trade-off but five, and a solution has to hold all of them at once.

**T1. Context versus retention.** An assistant is useful when it remembers what was said earlier and what it knows about the customer. The rules in Section \ref{sec:bg-regulation} require that personal data is kept only as long as its purpose needs and erased when asked. Derived memory makes this harder, because it is created by the system rather than written by the customer, who therefore cannot easily see or correct it (Section \ref{sec:bg-architectures}).

**T2. Data boundary versus understanding.** Removing personal data before inference protects the customer, but a model that cannot see a policy number or a date may not be able to answer the question. Redaction also lowers identifiability rather than removing it (Section \ref{sec:bg-privacy-nlp}), so the boundary reduces risk without ending the obligations.

**T3. Strictness versus usefulness.** Requiring every answer to pass every check pushes the assistant towards narrow, scripted replies and gives up what a generative model offers. Accepting a lower pass rate keeps answers natural but lets some unsafe answers through (Section \ref{sec:bg-evaluation}). An error in a general explanation and an error in a coverage amount are not equally serious, so one threshold for all answers is either too strict or too loose.

**T4. Auditability versus non-retention.** A regulator may ask what the assistant did and why. The usual way to answer is to keep the conversation. If the conversation is not kept, the evidence has to come from somewhere else.

**T5. Tool use versus the data boundary.** A modern assistant does more than write text. It knows which tools are available to it and can decide to call one, for example a tool that takes a policy number and returns the policy's details. This opens a second path across the boundary that redacting the customer's message does not cover, in two directions.

- *Going out (tool arguments).* The tool needs the real policy number, but under T2 the model only sees a surrogate such as `[POLICY_1]`. The mapping from surrogate to value lives only on the device, so a tool running on the backend cannot resolve it. Either the real value is sent to the model after all, which defeats the boundary, or something on the device must resolve it.
- *Coming back (tool results).* Whatever the tool returns (policyholder name, address, beneficiaries, coverage amounts) enters the model's context and can surface in its reply, its logs and its traces. Redacting the customer's input is not enough if the tool result is passed to the model unredacted.

Two patterns answer this differently:

1. **Model-executed tools.** The model calls the tool itself. Arguments must be resolved somewhere the real value is allowed to be, and the tool's result must itself be redacted or reduced to what the answer needs before the model sees it. The model can then reason over the result ("does this policy cover physiotherapy, and how much is left?"), but every field it sees widens what crosses the boundary.
2. **Device-side system actions.** The model does not call the tool. It proposes an action, such as *show policy details for `[POLICY_1]`*. A handler on the device resolves the surrogate from its own vault and makes an authenticated request to the business API as the customer, then shows the result in a prebuilt screen in the app. The policy details travel only between the business system that already holds them and the customer's device. They never reach the model, and no intermediary keeps them. The cost is that the model cannot reason over what it never sees: it can route the customer to the answer, but it cannot write an answer that depends on the details.

The question is therefore not only *what* the model may see but *who executes the tool*. A design may need both patterns, chosen by the kind of request: a device-side action where showing the data is enough, a model-executed tool with a redacted result where the model has to reason over it. Which requests belong where is itself a governance decision, and it links T5 to the risk tiers of T3.

**Stating the threshold problem.** T3 can be made precise with the risk–coverage view introduced in Section \ref{sec:bg-evaluation}. Group answers into risk tiers $k$ (for example informational, action-routing and transactional). For a tier, let an evaluator accept an answer when its checks pass at threshold $\tau$. Two quantities follow:

- **coverage** $C_k(\tau)$: the share of turns in tier $k$ that are answered generatively, rather than declined, deferred to a human or replaced by a scripted reply;
- **risk** $R_k(\tau)$: the share of accepted answers in tier $k$ that are unsafe, for example wrong, unsupported by sources, or leaking personal data.

Raising $\tau$ lowers $R_k$ and lowers $C_k$. The organisation sets, for each tier, the highest risk it can accept, $r^*_k$. The threshold problem is then to choose, for each tier, the threshold that keeps the most coverage while staying within that limit:

$$\tau^*_k = \arg\max_{\tau}\; C_k(\tau) \quad \text{subject to} \quad R_k(\tau) \le r^*_k$$

The *knee point* of Chapter 1 is where further tightening buys little reduction in risk for a large loss of coverage. Two points matter here. First, $r^*_k$ is a decision for the organisation and its regulator, not something this thesis can set; the contribution is the method for measuring $R_k$ and $C_k$ and choosing $\tau^*_k$, not universal values. Second, a 100% pass requirement corresponds to the most demanding threshold for every tier, and the question is how much coverage that costs where it is not needed.
:::

## Requirements {#sec:problem-requirements}

**[YOU WRITE]**

::: guide
**Draft**

From the constraints in Section \ref{sec:bg-regulation} and the five tensions above, a solution must meet the following requirements. Chapter \ref{sec:architecture} shows how the proposed architecture meets each one, and Chapter \ref{sec:discussion} returns to whether it does.

| Id | Requirement | From |
|---|---|---|
| R1 | Conversational content and derived memory are not kept on the backend by default | Retention limits (PDPO DPP2(2); GDPR Art. 5); T1 |
| R2 | The customer can see, correct and erase what the assistant remembers, and erasure reaches every copy | Erasure (PDPO s. 26; GDPR Art. 17); T1 |
| R3 | Personal, health and financial identifiers are redacted or tokenised before data leaves the device, with a further check on the server side | Minimisation (PCPD framework; HIPAA minimum necessary); T2 |
| R4 | The assistant can still give useful, context-aware answers under R1–R3 | T1, T2 |
| R5 | Each answer is checked in proportion to its risk, with human review or opt-out available for high-risk cases | HKMA 2024; EU AI Act; T3 |
| R6 | Every decision can be traced (what was called, under which rules and model versions, with what outcome) without keeping the conversation | Audit and accountability; T4 |
| R7 | The design runs on ordinary mobile devices at a latency customers accept | Practicality |
| R8 | The cost does not grow with one isolated runtime per customer | Practicality (Section \ref{sec:bg-architectures}) |
| R9 | Tool use does not breach the data boundary: identifiers in tool arguments are resolved only where the real value may be, tool results are redacted or reduced before the model sees them, and data that only needs to be shown to the customer can be fetched and displayed on the device without passing through the model | Minimisation; T2, T5 |
:::

## Research questions {#sec:rq}

**[YOU WRITE]**

::: guide
**Draft**

The thesis asks four questions. Each comes with a hypothesis that the experiments in Chapter \ref{sec:experiments} can support or refute.

**RQ1. Where should conversational memory and context reside so that an assistant stays useful while meeting the retention, erasure and audit constraints?**

- *H1:* Keeping conversational content and derived memory on the device, and sending the model only a context assembled there (extracted facts plus recent turns), gives task success close to sending the full history, at lower token cost, while keeping nothing conversational on the backend.
- *Tested by:* Experiment B, comparing full history, recent turns only, on-device facts plus recent turns, and no memory (Section \ref{sec:exp-b}).

**RQ2. How can personal, health and financial data be kept within its boundary at the point of inference, both in what the customer types and in what tools send and return, within the limits of a mobile device?**

- *H2:* A hybrid redactor, combining deterministic rules with check digits and a small quantised NER model, detects more sensitive entities than rules alone, particularly names, addresses and free-text health details, without a meaningful loss of precision on structured identifiers.
- *H2b:* For requests that need business data, routing them as device-side system actions keeps that data entirely out of the model's context while completing the task about as often as model-executed tools with redacted results; model-executed tools remain necessary for requests where the answer depends on reasoning over the data.
- *Tested by:* Experiment A, per-entity precision, recall and F1, including adversarial cases (Section \ref{sec:exp-a}). H2b needs a tool-use extension: compare task success and the personal data reaching the model under the two patterns, by kind of request. *[Decide whether this extends Experiment B or becomes its own experiment in Chapter \ref{sec:experiments}.]*

**RQ3. How can output checks be strict enough for regulated use without collapsing the value of a generative model?**

- *H3:* Setting a separate acceptance threshold per risk tier keeps the risk of each tier within its limit while answering more turns generatively than a single threshold strict enough for the highest-risk tier.
- *Tested by:* Experiment C, measuring risk and coverage across thresholds for three tiers and locating the knee point (Section \ref{sec:exp-c}).

**RQ4. Is the resulting architecture feasible on representative mobile hardware?**

- *H4:* On-device redaction and context assembly add a small fraction of end-to-end latency compared with network and model inference, on current mid-range iOS and Android devices.
- *Tested by:* Experiments A and D, latency per stage at p50 and p95 (Sections \ref{sec:exp-a} and \ref{sec:exp-d}).

| RQ | Main chapters | Experiment | Requirements addressed |
|---|---|---|---|
| RQ1 | \ref{sec:architecture}, \ref{sec:memory}, \ref{sec:audit} | B | R1, R2, R4, R6 |
| RQ2 | \ref{sec:pii}, \ref{sec:architecture} | A, tool-use extension | R3, R9 |
| RQ3 | \ref{sec:output-governance} | C | R5 |
| RQ4 | \ref{sec:architecture}, \ref{sec:experiments} | A, D | R7, R8 |
:::

::: guide
Decide, before running the experiments, what result would count as *supporting* each hypothesis, for example "task success within 5 points of full history" for H1. Writing the bar down now, and committing it, is part of the public record and protects you against fitting the bar to the results later.
:::

## Assumptions and scope {#sec:problem-scope}

**[YOU WRITE]**

::: guide
**Draft**

*Trust assumptions.* The customer's device is trusted to hold the customer's own data; it is protected by the operating system's storage encryption and app sandbox. The backend and the LLM provider are treated as *honest but curious*: they follow the protocol, but anything they receive may be logged, retained or exposed, so the design minimises what they receive. The LLM provider is assumed to offer a no-retention inference endpoint, but the design does not rely on that alone.

*Out of scope.* A compromised or rooted device; an attacker who already controls the customer's account; attacks on the model itself such as prompt injection, beyond the output checks of Chapter \ref{sec:output-governance}; voice and image input; and the training or fine-tuning of foundation models. Regulations are used to derive design constraints, not to give legal advice for any jurisdiction (Section \ref{sec:intro-objectives}).

*Data.* All experiments use synthetic conversations, because real customer conversations are not kept and must not be used. Chapter \ref{sec:threats} discusses what this means for the validity of the results.
:::
