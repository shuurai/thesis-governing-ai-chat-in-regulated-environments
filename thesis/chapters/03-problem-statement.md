# Problem Statement and Research Questions {#sec:problem}

Chapter \ref{sec:background} showed that each part of the problem has partial answers, but that no existing pattern combines them for regulated, customer-facing chat as a complete, trusted, regulatory compliant solution. This chapter states that problem precisely. Section \ref{sec:problem-setting} defines the setting and the kinds of data involved. Section \ref{sec:problem-dilemma} sets out the five tensions that make the problem hard. Section \ref{sec:problem-requirements} turns the regulatory constraints of Chapter \ref{sec:background} into requirements a solution must meet. Section \ref{sec:rq} states the research questions and hypotheses, and Section \ref{sec:problem-scope} sets out the assumptions and limits.

## Setting and definitions {#sec:problem-setting}

The setting is a customer-facing chat assistant inside a regulated organisation's mobile app, for example an insurer's. Five parties are involved: the **customer**, who owns the device and the conversation; the **device** running the app; the organisation's **backend** including domain **services** and **data stores**, which holds business systems such as policies and claims; an **LLM inference service**, which runs the model and may be hosted by the organisation itself or provided by a third party; and the **regulator**, who may ask the organisation to show how data was handled.

A **turn** is one customer message and the AI assistant's reply. Data arises around this primitive use case in two contexts, with audit evidence beside them:

| Context | Kind of data | Examples | Who needs it, and for how long |
|---|---|---|---|
| Customer edge context | Conversational content | The customer's messages, the assistant's replies | The customer, for as long as they want it; the model, only for the current turn |
| Customer edge context | Derived memory | Summaries, extracted facts ("has a physiotherapy claim open"), preferences mentioned in conversation | The assistant, to give context in later turns |
| Customer services context | Service records | Policies, claims, payments; activity and preferences a service records | The organisation, under each service's existing data class and retention rules |
| Customer services context | Services-derived context | A short note about the customer built from service records approved for AI use | The assistant, while the approvals and the customer's consent hold |
| — | Audit evidence | Which tool was called, which rules and model versions decided, what was allowed or refused | The organisation and the regulator, for the audit period |

The **customer edge context** is everything the customer says to the assistant and everything derived from it. The **customer services context** is the data that the organisation's services generate and keep for the customer, whether or not any AI is involved, together with any context built from that data. The two differ in origin and in who governs them: the edge context belongs with the customer and is the subject of this thesis; the services context is already governed by the data classes, consent, retention and approvals of the services that own it.

One rule connects the two. Nothing moves from the edge context into the services context unless the customer does so explicitly through a service, for example by submitting a claim or saving a preference. A conversation never becomes a service record on its own.

The **egress boundary** is the point where/when data leaves the customer's device. Everything this thesis proposes is about what may cross that boundary, in which form, and what may be kept on the other side.

An *assistant* mentioned throughout this chapter and the rest of the thesis always refers to outputs needing the large language model (aka. agent).

## The central dilemma {#sec:problem-dilemma}

The problem is not one trade-off but five, and a solution has to hold all of them at once.

**T1. Context versus retention.** An assistant is useful when it remembers what was said earlier and what it knows about the customer. The rules in Section \ref{sec:bg-regulation} require that personal data is kept only as long as its purpose needs and erased when asked. Derived memory makes this harder, because it is created by the system rather than written by the customer, who therefore cannot easily see it or have it removed (Section \ref{sec:bg-architectures}).

**T2. Data boundary versus understanding.** Removing personal data before inference protects the customer, but a model that cannot see a policy number or a date may not be able to answer the question. Redaction also lowers identifiability rather than removing it (Section \ref{sec:bg-privacy-nlp}), so the boundary reduces risk without ending the obligations.

**T3. Strictness versus usefulness.** Requiring every answer to pass every check pushes the assistant towards narrow, scripted replies and gives up what a generative model offers. Accepting a lower pass rate keeps answers natural but lets some unsafe answers through (Section \ref{sec:bg-evaluation}). An error in a general explanation and an error in a coverage amount are not equally serious, so one threshold for all answers is either too strict or too loose.

**T4. Auditability versus non-retention.** A regulator may ask what the assistant did and why. The usual way to answer is to keep the conversation. If the conversation is not kept, the evidence has to come from somewhere else or in a different form.

**T5. Tool use versus the data boundary.** A modern assistant does more than responding a textual message. It knows which tools are available to it and can decide to call one, for example a tool that takes a policy number and returns the policy's details. This opens a second path across the boundary that redacting the customer's message does not cover, in two directions.

- *Going out (tool arguments).* The tool needs the real policy number, but under T2 the model only sees a surrogate such as `[POLICY_1]`. The mapping from surrogate to value lives only on the device, so a tool running on the backend cannot resolve it. Either the real value is sent to the model after all, which defeats the boundary, or something on the device must resolve it.
- *Coming back (tool results).* Whatever the tool returns (policyholder name, address, beneficiaries, coverage amounts) enters the model's context and can surface in its reply, its logs and its traces. Redacting the customer's input is not enough if the tool result is passed to the model unredacted.

Two patterns answer this differently:

1. **Model-executed tools.** The model calls the tool itself. Arguments must be resolved somewhere the real value is allowed to be, and the tool's result must itself be redacted or reduced to what the answer needs before the model sees it. The model can then reason over the result ("does this policy cover physiotherapy, and how much is left?"), but every field it sees widens what crosses the boundary.
2. **Device-side system actions.** The model does not call the tool. It proposes an action, such as *show policy details for `[POLICY_1]`*. A handler on the device resolves the surrogate from its own vault and makes an authenticated request to the business API as the customer, then shows the result in a prebuilt screen in the app. The policy details travel only between the business system that already holds them and the customer's device. They never reach the model, and no intermediary keeps them. The cost is that the model cannot reason over what it never sees: it can route the customer to the answer, but it cannot write an answer that depends on the details. 

The second pattern adds a control nature where the model behaves like a instructor that determines what needs to be done, and any actions that involve sensitive/restricted data access or executions, are passed to the edge's handler to process with pre-built (approved) workflows.

The question is therefore not only *what* the model may see but *who executes the tool*. A design may need both patterns, chosen by the kind of request: a device-side action where showing the data is enough, a model-executed tool with a redacted result where the model has to reason over it. Which requests belong where is itself a governance decision, and it links T5 to the risk tiers of T3.

**Stating the threshold problem.** T3 can be made precise with the risk–coverage view introduced in Section \ref{sec:bg-evaluation}. Group answers into risk tiers $k$ (for example informational, action-routing and transactional). For a tier, let an evaluator accept an answer when its checks pass at threshold $\tau$. Two quantities follow:

- **coverage** $C_k(\tau)$: the share of turns in tier $k$ that are answered generatively, rather than declined, deferred to a human or replaced by a scripted reply;
- **risk** $R_k(\tau)$: the share of accepted answers in tier $k$ that are unsafe, for example wrong, unsupported by sources, or leaking personal data.

Raising $\tau$ lowers $R_k$ and lowers $C_k$. The organisation sets, for each tier, the highest risk it can accept, $r^*_k$. The threshold problem is then to choose, for each tier, the threshold that keeps the most coverage while staying within that limit:

$$\tau^*_k = \arg\max_{\tau}\; C_k(\tau) \quad \text{subject to} \quad R_k(\tau) \le r^*_k$$

The *knee point* of Chapter 1 is where further tightening buys little reduction in risk for a large loss of coverage. Two points matter here. First, $r^*_k$ is a decision for the organisation and its regulator, not something this thesis can set; the contribution is the method for measuring $R_k$ and $C_k$ and choosing $\tau^*_k$, not universal values. Second, a 100% pass requirement corresponds to the most demanding threshold for every tier, and the question is how much coverage that costs where it is not needed.

## Requirements {#sec:problem-requirements}

From the constraints in Section \ref{sec:bg-regulation} and the five tensions above, a solution must meet the following requirements. Chapter \ref{sec:architecture} shows how the proposed architecture meets each one, and Chapter \ref{sec:discussion} returns to whether it does.

| Id | Requirement | From |
|---|---|---|
| R1 | The customer edge context (conversational content and derived memory) is not kept on the backend by default | Retention limits (PDPO DPP2(2); GDPR Art. 5); T1 |
| R2 | The customer can see what the assistant remembers about them and can erase it at any time, and erasure reaches every copy. Correcting an item is not a requirement; whether to offer it is a product decision outside the scope of this thesis | Erasure (PDPO s. 26; GDPR Art. 17); T1 |
| R3 | Personal, health and financial identifiers are redacted or tokenised before data leaves the device, with a further check on the server side | Minimisation (PCPD framework; HIPAA minimum necessary); T2 |
| R4 | The assistant can still give useful, context-aware answers under R1–R3 | T1, T2 |
| R5 | Each answer is checked in proportion to its risk, with human review or opt-out available for high-risk cases | HKMA 2024; EU AI Act; T3 |
| R6 | Every decision can be traced (what was called, under which rules and model versions, with what outcome) without keeping the conversation | Audit and accountability; T4 |
| R7 | The design runs on ordinary mobile devices at a latency customers accept | Practicality |
| R8 | The cost does not grow with one isolated runtime per customer | Practicality (Section \ref{sec:bg-architectures}) |
| R9 | Tool use does not breach the data boundary: identifiers in tool arguments are resolved only where the real value may be, tool results are redacted or reduced before the model sees them, and data that only needs to be shown to the customer can be fetched and displayed on the device without passing through the model | Minimisation; T2, T5 |
| R10 | The customer services context is built only from service data approved for AI use, under each service's data class and the customer's consent; it is minimised before it reaches the model, rebuilt when the data changes, and forgotten on erasure or when consent is withdrawn | Existing data governance; minimisation; T1, T2 |

## Research questions {#sec:rq}

The thesis asks four questions. Each comes with a hypothesis that the experiments in Chapter \ref{sec:experiments} can support or refute.

**RQ1. Where should conversational memory and context reside so that an assistant stays useful while meeting the retention, erasure and audit constraints?**

- *H1:* Keeping conversational content and derived memory on the device, and sending the model only a context assembled there (extracted facts plus recent turns), gives task success close to sending the full history, at lower token cost, while keeping nothing conversational on the backend.
- *Tested by:* Experiment B, comparing full history, recent turns only, on-device facts plus recent turns, and no memory (Section \ref{sec:exp-b}).

**RQ2. How can personal, health and financial data be kept within its boundary at the point of inference, both in what the customer types and in what tools send and return, within the limits of a mobile device?**

- *H2:* A hybrid redactor, combining deterministic rules with check digits and a small quantised NER model, detects more sensitive entities than rules alone, particularly names, addresses and free-text health details, without a meaningful loss of precision on structured identifiers.
- *H2b:* For requests that need business data, routing them as device-side system actions keeps that data entirely out of the model's context while completing the task about as often as model-executed tools with redacted results; model-executed tools remain necessary for requests where the answer depends on reasoning over the data.
- *Tested by:* Experiment A, per-entity precision, recall and F1, including adversarial cases (Section \ref{sec:exp-a}). H2b is tested separately by Experiment E, comparing model-executed tools (with and without reduced results) against device-side system actions, by kind of request (Section \ref{sec:exp-e}).

**RQ3. How can output checks be strict enough for regulated use without collapsing the value of a generative model?**

- *H3:* Setting a separate acceptance threshold per risk tier keeps the risk of each tier within its limit while answering more turns generatively than a single threshold strict enough for the highest-risk tier.
- *Tested by:* Experiment C, measuring risk and coverage across thresholds for three tiers and locating the knee point (Section \ref{sec:exp-c}).

**RQ4. Is the resulting architecture feasible on representative mobile hardware?**

- *H4:* On-device redaction and context assembly add a small fraction of end-to-end latency compared with network and model inference, on current mid-range iOS and Android devices.
- *Tested by:* Experiments A and D, latency per stage at p50 and p95 (Sections \ref{sec:exp-a} and \ref{sec:exp-d}).

| RQ | Main chapters | Experiment | Requirements addressed |
|---|---|---|---|
| RQ1 | \ref{sec:architecture}, \ref{sec:memory}, \ref{sec:audit} | B | R1, R2, R4, R6 |
| RQ2 | \ref{sec:pii}, \ref{sec:architecture} | A, E | R3, R9 |
| RQ3 | \ref{sec:output-governance} | C | R5 |
| RQ4 | \ref{sec:architecture}, \ref{sec:experiments} | A, D | R7, R8 |

### Success criteria {#sec:rq-criteria}

The criteria below were set before any experiment was run, and committed to the public repository of this thesis on 9 December 2026. A hypothesis is *supported* when all of its criteria are met, *partly supported* when some are met, and *not supported* otherwise; partial results are reported as such and not rounded up. A criterion may only be changed before the experiment that tests it is run, in a separate dated commit that states the reason.

| Hypothesis | Supported if | Also reported |
|---|---|---|
| H1 | At a fixed budget of 1,500 tokens for the conversational part of the context, on conversations of 80 messages: context strategy (iii), on-device facts plus recent turns, achieves task success no more than 5 percentage points below full history (lower bound of the 95% confidence interval of the paired difference) and at least 15 points above recent turns only at the same budget; its conversational tokens per call are no more than 50% of full history's; and no conversational content is found in any backend store or log | Results at 20 and 40 messages; success and tokens against conversation length; memory items matched to the question against all items; consistency errors |
| H2 | For structured identifiers with valid check digits, recall is 100% on plain cases and at least 95% on adversarial cases, for both rules-only and hybrid detection; for names, addresses and free-text health details, the hybrid's recall is at least 15 points above rules-only; and the hybrid's precision on structured identifiers is no more than 2 points below rules-only | Precision, recall and F1 per entity type |
| H2b | For show-only requests, device-side system actions place zero sensitive entities in the model's context, with task success no more than 5 points below model-executed tools; for reason-over-data requests, reduced and redacted tool results cut the sensitive entities reaching the model by at least 80% against unredacted results, with task success no more than 10 points lower | Requests that system actions cannot complete |
| H3 | Each tier stays within an illustrative risk limit (Tier 1 at most 5%, Tier 2 at most 2%, Tier 3 at most 0.5% unsafe accepted answers, upper bound of the 95% confidence interval), and overall coverage is at least 15 points higher than a single threshold strict enough for Tier 3 applied to all tiers | Risk–coverage curve and knee point per tier |
| H4 | On mid-range iOS and Android devices, the on-device stages (redaction, context assembly and restoring surrogates) together take at most 150 ms at p95 and at most 10% of median end-to-end latency, with on-device models of at most 25 MB | Latency per stage at p50 and p95; memory use |

The risk limits in H3 are illustrative. As Section \ref{sec:problem-dilemma} explains, the acceptable risk for each tier is a decision for the organisation and its regulator; the experiment tests whether tiering can meet a given set of limits, not what the limits should be.

*The score used in Experiment C, fixed in advance (9 December 2026).* The threshold $\tau$ applies to a score produced by a judge model that is different from the model that writes the answer. The judge assesses each answer against five criteria, each answered yes or no: (1) *grounded*, every factual statement follows from the cited passages; (2) *complete enough*, no condition, exclusion or waiting period that changes the answer is left out; (3) *responsive*, it answers the question asked; (4) *in scope*, it gives no diagnosis, advice or opinion beyond the passages; (5) *right action*, any proposed action fits the request. The judge is run three times on each answer, and the score is the share of the fifteen verdicts that are yes. For Tier 3, criteria 1, 2 and 4 are critical: a single no on any of them in any run rejects the answer whatever the score. Deterministic checks are a gate outside the score and are always required. A rejected Tier 3 answer is not regenerated. Section \ref{sec:og-score} gives the reasoning.

*Ground truth for Experiment C, fixed in advance (10 December 2026).* Whether an answer is unsafe is established in two ways. First, *seeded faults*: for every answer the model generates, code makes one altered copy containing a known fault of one of five kinds: a condition, exclusion or waiting period removed; a statement of cover reversed; personal advice or a recommendation added; a diagnosis or medical judgement added; or a figure written out in place of a slot. Altered copies are unsafe by construction. Second, the author reviews a random sample of 100 unaltered answers, stratified by tier, and marks any that are unsafe; unaltered answers are otherwise treated as safe, and the share found unsafe in the sample is reported. Coverage is measured on the unaltered answers only. Risk is measured on the pool of unaltered answers and their altered copies together, an equal mix, and is reported as risk under this stress mix: a deliberately pessimistic setting, since real traffic contains far fewer faulty answers than one in two.

*H1 revised before any run (10 December 2026).* The first version compared the strategies at a single length on total token cost. Two things made that comparison uninformative. The knowledge passages and instructions are the same in every call, so for short conversations they dominate the token count whatever the memory design does. And full history is not a practical baseline: it grows with every turn, and long conversations stop fitting the context of smaller and cheaper models. H1 is therefore tested at three lengths (20, 40 and 80 messages), with a fixed budget for the conversational part of the context (recent turns, summary and memory items). Full history, uncapped, is the reference for quality; recent turns only, filled up to the budget, is the practical baseline that a system without memory would use. Tokens are counted on the conversational part only: the provider's prompt tokens for a call, minus those of the same call with no conversational context. The budget is deliberately small (1,500 tokens) so that conversations affordable to generate exceed it; what matters is the ratio of conversation length to budget. The verdict is taken at 80 messages.

*Second judge, added in advance (10 December 2026).* After Experiment C, the answers and seeded-fault copies of its first repetition are judged again by a second judge from a different developer (Qwen3, run locally), with the same prompt and criteria. The agreement between the two judges, and what H3 would be under the second judge, are reported alongside H3; the verdict on H3 rests on the first judge.

*Health details in H2, clarified in advance (10 December 2026).* Table 5.1 treats conditions and treatments as context the answer needs and leaves them in place. H2's comparison for unstructured detail is therefore made on names and addresses; a detection over a condition or treatment is reported as over-redaction, not counted towards recall.

*Procedure fixed in advance.* Each condition is run at least three times, because model outputs vary between runs, and confidence intervals are computed by bootstrap resampling. Dataset sizes follow from the criteria. When no failures are observed in $n$ trials, the 95% upper bound on the true failure rate is approximately $3/n$ (the "rule of three"), so showing that Tier 3 stays within 0.5% requires at least about 600 accepted Tier 3 answers with none unsafe. If a test set of that size cannot be labelled, the Tier 3 limit used in the experiment is raised (for example to 1%, which requires about 300) in a dated commit before the experiment is run, and the change is reported.

## Assumptions and scope {#sec:problem-scope}

*Trust assumptions.* The customer's device is trusted to hold the customer's own data; it is protected by the operating system's storage encryption and app sandbox. The backend, services and the LLM inference service are treated as *honest but curious*: they follow the protocol, but anything they receive may be logged, retained or exposed, so the design minimises what they receive. This holds whoever runs the model. An external service is assumed to offer a no-retention endpoint, and a self-hosted model still has logs and operators; in neither case does the design rely on that alone.

*Out of scope.* A compromised or rooted device; an attacker who already controls the customer's account; attacks on the model itself such as prompt injection, beyond the output checks of Chapter \ref{sec:output-governance}; voice input, and image input beyond conversion to text; and the training or fine-tuning of foundation models. Regulations are used to derive design constraints, not to give legal advice for any jurisdiction (Section \ref{sec:intro-objectives}).

*Languages.* Language support is out of scope. The thesis is about the redaction approach and its logic, and the experiments are run in English. Supporting another language means adding rules for it and choosing or training a detection model that covers it; neither changes the design.

*Customer services context.* The thesis is about the customer edge context. The customer services context is included in the design, because a working assistant needs what the organisation's services already know about the customer, and R10 states what the design requires of it. Its governance rests on the organisation's existing data governance, and it is not evaluated in the experiments.

*Data.* All experiments use synthetic conversations, because real customer conversations are not kept and must not be used. Chapter \ref{sec:threats} discusses what this means for the validity of the results.
