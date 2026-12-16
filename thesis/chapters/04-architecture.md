# Proposed Architecture: Edge-First Compliant Chat Framework {#sec:architecture}

Chapter \ref{sec:problem} stated the problem as five tensions (T1–T5) and ten requirements (R1–R10), and this chapter presents the architecture proposed to meet them. It starts with the overall picture, i.e. where each kind of data lives and what is allowed to cross the egress boundary and the inference boundary (Section \ref{sec:arch-overview}). The design principles follow, one for each tension (Section \ref{sec:arch-principles}), then the components (Section \ref{sec:arch-components}) and a single turn followed through them (Section \ref{sec:arch-flow}). Section \ref{sec:arch-requirements} maps the requirements to the components that meet them, and Section \ref{sec:arch-case} lists which parts are built in the case product and which are only proposed. Chapters \ref{sec:pii} to \ref{sec:audit} then go into the individual parts in more detail.

## Overview {#sec:arch-overview}

![The proposed edge-first architecture. Three zones of decreasing trust are separated by the egress boundary and the inference boundary. Numbered flows show the scope in which data leaves each zone. The figure shows the proposed design; Section \ref{sec:arch-case} states which parts are built.](thesis/figures/architecture.pdf){#fig:architecture width=100%}

The architecture divides the system into three zones of decreasing trust, which are the customer's device, the organization's backend, and the LLM inference (Figure \ref{fig:architecture}). After a turn has ended, the device is the only place where conversational content exists in readable form, as the backend processes each turn and then keeps nothing conversational. The model only sees what the backend sends it for a single inference, whether the organization hosts the model itself or uses an external service.

Table \ref{tbl:arch-zones} places the kinds of data from Section \ref{sec:problem-setting} in these zones.

| Context | Kind of data | Lives | Reaches the backend or the model as | Kept by the backend |
|---|---|---|---|---|
| Customer edge context | Conversational content | Device (readable chat) | Tokenized text, for the current turn only | No |
| Customer edge context | Session context and derived memory | Device (sealed session context; memory items) | A sealed, expiring context the device carries but cannot alter | No |
| Customer services context | Service records | Backend business systems | To the device directly, for display; to the model only as reduced fields or value slots | Yes, under existing rules |
| Customer services context | Services-derived context | Backend, sealed | To the model as a short, minimized note built from approved items | Yes, while approvals and consent hold |
| — | Audit evidence | Backend audit log | Written by the backend as hashes, identifiers and codes | Yes, without conversational content |

Table: Where each kind of data lives in the design \label{tbl:arch-zones}

The design is therefore a hybrid in the sense of Section \ref{sec:bg-architectures}. The model, the approved knowledge and the business tools stay on the server, where the organization can govern them, while the customer's words and what is remembered about them stay on the customer's own device.

## Core principles {#sec:arch-principles}

Eight principles shape the solution design. The first five answer the five tensions in order, and the last three apply across all of them.

**P1. Memory stays with the customer (T1).** The readable conversation is stored only on the device. What the model needs from earlier turns is injected as a *sealed session context*, i.e. a bounded record of the recent turns and a summary of limited length for the whole chat session. The backend seals it with a key held by the key service, hands it to the device, and the device sends it back with the next message. The backend opens it for that turn only and keeps no copy, while the device can carry it but cannot read it. As it is bounded (a fixed number of turns and a size-limited summary) and expires, the context cannot grow into a customer biography over time. It is also bound to the customer and the session, so the device cannot edit it, which closes a known prompt attack where a forged "the assistant said" turn is used to steer the model. Finally, since it is sealed with a key held for that customer, destroying the key makes every outstanding context unreadable at once, which gives erasure a precise technical meaning (R2).

**P2. Nothing identifying leaves unredacted (T2).** Detection and tokenization run on the device, before the message is sent. The mapping from surrogate to value stays in a vault on the device for the life of the chat, and the assistant's reply is restored there. The backend runs the same detection again on whatever arrives. Under this design a detection on the server should not normally happen, so when it does it is counted as a *leak*, i.e. evidence that the device missed something. Leaks are counted by entity type and watched as a quality signal.

**P3. Risk decides how strict the checks are (T3).** Every request is assigned a risk tier, and every answer is checked. Depending on the tier, different checks apply, the acceptance threshold is more or less strict, and the fallback when an answer fails is different (Chapter \ref{sec:output-governance}).

**P4. Evidence without content (T4).** For every turn the backend writes an append-only record of what happened: the route taken, the tier, the tools and sources used with their versions, the rules and model versions that decided, the outcome, and hashes of the tokenized question and the final answer. It does not record the question or the answer in persistence.

**P5. The right executor for each tool (T5).** The model can only propose, and it does not hold the keys to any business system. Business data that only needs to be *shown* is fetched and displayed on the device as a system action. Business data the model must *reason over* reaches it through a gateway that passes only the fields declared as visible to the model.

**P6. Figures are filled in, never generated.** Amounts, limits, dates and other values that must be exactly right are not written by the model. Approved values are held as named facts. The model receives a labeled slot in place of the value ("physiotherapy annual limit") and writes its sentence around the slot. After the answer has passed its checks, the backend or the edge handler fills the slot with the approved value, formatted for the customer's locale. A check refuses any number the model writes on its own. Therefore the model cannot misquote a figure it never saw, nor round it or add it up, and the same mechanism also keeps customer-specific values out of its context. This is the primary way the design gets deterministic correctness for the highest-risk content, without having to script the whole reply, and without even a 0.1% chance of the model outputting a wrong numeric value.

**P7. Only approved content and approved tool chains run.** The model answers from knowledge the organization has approved, with clinical and financial content approved by a person competent in that field before it can be used. The model can call only tools that are registered, switched on by the organization, and approved for the data they touch.

**P8. Two contexts, one explicit bridge.** The two contexts defined in Section \ref{sec:problem-setting} are kept apart. The edge context stays on the device (P1), and the services context stays on the backend under the governance of the services that own the data. Data only goes from the edge context into the services context through the explicit step described there, e.g. the customer submitting a claim. In the other direction, the services context reaches the model only as a short note built ahead of time from items approved for AI use, minimized and with exact values as slots (P6).

**Session context: sealed.** The customer can read the chat history and the long-term memory items (Chapter \ref{sec:memory}), and can erase both. The sealed context itself is not shown, however it is not a separate record of the customer either, as it is a working copy derived entirely from the chat the customer can read, and it is bounded, expires and is erased together with that chat. Therefore R2 (see and erase) is met for everything the assistant remembers. The customer has the right to clear all the memory context stored on the edge device at any point in time by starting a new chat, and simply clearing the session has more or less the same effect.

## Components {#sec:arch-components}

*On the device*

- **Chat store.** The readable conversation, in the app's protected storage, for the signed-in customer. Cleared by *New chat*, expiry, sign-out or erasure.
- **Redactor.** Normalization, rules with check digits, and a small NER model (Chapter \ref{sec:pii}).
- **Token vault.** Surrogate-to-value mapping for the current chat; the same value keeps the same surrogate across turns. Cleared with the chat.
- **Context carrier.** Holds the sealed session context between turns and returns it with each message.
- **Memory store and memory view.** Long-term memory items the customer can read and delete (Chapter \ref{sec:memory}).
- **Action handler.** Carries out system actions proposed by the model: resolves surrogates from the vault, calls the business API as the customer, and renders the result in a prebuilt screen. Principle P6 also applies to the action handler on the device.

*On the backend*

- **API gateway.** Authenticates the customer, enforces scope and rate limits, runs the second redaction pass and counts leaks.
- **Turn pipeline.** The fixed sequence of steps for a turn (Section \ref{sec:arch-flow}). The model is called at two points only, *understand* and *answer*; everything between and after is code.
- **Safety rules.** Word lists and rules applied before any model call (crisis, abuse, request for a person).
- **Knowledge and facts.** Approved articles and named values, with versions, effective dates and the groups of customers they apply to.
- **Tool registry and tool gateway.** The approved tools; for each, the fields the model may see.
- **Evaluators.** Deterministic checks, and a judge model different from the answering model (Chapter \ref{sec:output-governance}).
- **Audit log.** Append-only turn records without conversational content (Chapter \ref{sec:audit}).
- **Services context.** A short note about the customer, built ahead of time from service data approved for AI use, kept sealed, rebuilt when that data changes and forgotten on erasure or when consent is withdrawn. It is the only part of the customer services context the model receives outside a tool call.
- **Key service.** Holds a data key per customer, used to seal that customer's session contexts; destroying it is part of erasure.

*Outside*

- **LLM inference.** A model endpoint, self-hosted or external, treated as honest but curious either way (Section \ref{sec:problem-scope}); an external service should offer no retention. It receives tokenized text, slots in place of values, and reduced tool results.
- **Observability.** Traces with masked payloads and short retention, kept separate from the audit log. If the content of model calls is captured for debugging, what the model writes back has to be masked as well, as the non-retention test showed (Section \ref{sec:exp-b}).
- **Explainability.** Explainability comes from a combination of components, including but not limited to the evaluators, the audit log, and application specific trails such as the decision trails of navigation or recommendation engines.

## The life of a turn {#sec:arch-flow}

![One turn through the proposed architecture. The two tool paths are optional and occur at different points: a model-executed tool before the answer is written (Path B), and a system action on the device after the reply arrives (Path A).](thesis/figures/turn-sequence.pdf){#fig:turn width=100%}

Figure \ref{fig:turn} shows the sequence; the steps below follow it.

Consider a customer who asks: *"Is physiotherapy covered under policy NW-48291375-4, and how much is left this year?"*

1. **Device: redact.** The redactor replaces the policy number with `[POLICY_1]` and records the mapping in the vault. The message leaves the device as tokenized text, together with the sealed session context from the previous turn.
2. **Gateway: admit.** The gateway authenticates the customer and runs the second redaction pass. Finding nothing, it counts no leak.
3. **Pipeline: open and pre-check.** The sealed context is opened; an altered, expired or foreign context is refused and a new chat begins. Safety rules run on the message before any model is called. A crisis match ends the turn here with the approved safety message.
4. **Model: understand.** The first model call classifies the request: its route (here, a plan question plus a balance), its language, and a search query. Rules, not the model, then decide the final route and the **risk tier**; where signals disagree the higher tier applies.
5. **Pipeline: retrieve.** Approved knowledge is searched. Passages reach the model with slots in place of values, for example `[[F1: physiotherapy annual limit]]`. If nothing relevant and approved is found, the turn is declined with a way to reach a person, instead of letting the model improvise. The pipeline also adds the customer services context, where one exists and its approvals hold.
6. **Tool path, chosen by tier and kind of request (P5).**
   - *"How much is left"* depends on the customer's own claims, a Tier 3 value. **Path A, system action:** the model's answer proposes *show remaining physiotherapy benefit for `[POLICY_1]`*. The device resolves the surrogate, calls the policy API as the customer, and shows the balance in a prebuilt screen. The balance never reaches the model.
   - **Path B, model-executed tool:** where the answer must reason over the data, the tool gateway obtains the real argument through a channel that does not pass through the model, calls the API, and returns only the declared fields, with values as slots where they must be exact.
7. **Model: answer.** The second model call writes the reply from the passages, in the customer's language, using slots for figures and proposing any actions as structured items, not prose.
8. **Evaluators: check.** Deterministic checks run first: every claim cites an approved source, only the slots that were given are used, no other numbers appear, no personal data appears, forbidden statements are absent, the language is right. Then, according to the tier, the judge model scores the answer against its sources. If the answer fails, the tier's fallback applies (Section \ref{sec:og-fallbacks}).
9. **Pipeline: fill, seal, record.** Slots are filled with approved values. The session context is updated and sealed again. A turn record is written to the audit log.
10. **Device: restore and store.** The device restores surrogates in the reply, shows the answer and any action, and saves the turn in the chat store with the new sealed context.

Table \ref{tbl:arch-executor} summarizes how tier and kind of request select the executor.

| Tier | Kind of request | Executor | What the model sees |
|---|---|---|---|
| 1 Informational | General explanation | Model answers from approved knowledge | Passages; slots for any figures |
| 2 Action-routing | Open a journey, show a record | System action on the device | Nothing about the record |
| 3 Transactional | Customer-specific value to display | System action on the device | Nothing about the value |
| 3 Transactional | Answer that depends on reasoning over customer data | Model-executed tool through the gateway, stricter checks, human review where required | Declared fields only; exact values as slots |

Table: How the tier and the kind of request select the executor of a tool \label{tbl:arch-executor}

## How the design meets the requirements {#sec:arch-requirements}

Table \ref{tbl:arch-requirements} sets out how the design meets each requirement, its limits, and where each is examined and tested.

| Req. | Met by | Limits | Examined in | Tested by |
|-------|----------------------------------|--------------------------|---------------|------------------|
| R1 | Chat store on the device; sealed session context carried by the device; backend keeps no conversational content | The backend reads the context during each turn | Ch. \ref{sec:memory} | Exp. B |
| R2 | Memory view; *New chat*; destroying the customer's key makes all sealed contexts unreadable | The summary inside the sealed context is not itself shown, only the chat it is derived from; device backups must be handled | Ch. \ref{sec:memory} | — |
| R3 | Device redactor and vault; second pass with leak counting at the gateway | Lowers identifiability, does not remove it | Ch. \ref{sec:pii} | Exp. A |
| R4 | Bounded recent turns, running summary and memory items assembled per turn | Bounded context forgets older detail | Ch. \ref{sec:memory} | Exp. B |
| R5 | Tier assignment; deterministic checks; judge model; fallbacks; hand-over to a person; approval of clinical and financial content | Thresholds are organization-specific | Ch. \ref{sec:output-governance} | Exp. C |
| R6 | Turn records with hashes, versions, tier, route and outcome | Hashes of short values need a keyed hash | Ch. \ref{sec:audit} | — |
| R7 | Small on-device model; rules first | Depends on device class | Ch. \ref{sec:pii} | Exp. A, D |
| R8 | Shared, stateless backend; per-customer state is a key and a device-held context | — | Ch. \ref{sec:discussion} | — |
| R9 | System actions; tool gateway with declared fields; value slots | Model cannot reason over what it never sees | Ch. \ref{sec:pii} | Exp. E |
| R10 | Services context built from approved service data only; explicit bridge between the two contexts (P8) | Relies on the organization's data governance | Ch. \ref{sec:memory} | Outside the experiments |

Table: How the design meets each requirement \label{tbl:arch-requirements}

R2, R6 and R8 are argued by design rather than measured. R10 concerns the customer services context, which is part of the design but outside the experimental scope of this thesis (Section \ref{sec:problem-scope}).

## Implementation status in CareVoiceOS {#sec:arch-case}

The architecture grew out of work on the conversational concierge of CareVoiceOS (v4.0), by The CareVoice Limited, and parts of it run there today. Other parts are proposed in this thesis and are not yet built. This thesis is written as the reference design for that product. Where the two differ, the thesis describes the target design, and Table \ref{tbl:arch-status} lists the status as of December 2026. Chapter \ref{sec:cases} describes the product and the case in full.

| Element | Status |
|--------------------------------------------------------------------------------------|--------------|
| Conversation kept on the device; none stored on the backend | Built |
| Sealed, bounded, expiring session context carried by the device | Built |
| Turn records without text (hashes, identifiers, codes) | Built |
| Two model calls (understand, answer) with rules deciding the route between them | Built |
| Safety rules before any model call; hand-over to a person | Built |
| Answers only from approved knowledge; clinical and financial content approved by a competent person | Built |
| Value slots: figures filled in after the check, never generated | Built |
| Deterministic answer checks (citations, slots, numbers, language, forbidden statements) | Built |
| Redaction on the server: normalization, rules with check digits, rules by market that operators can edit | Built |
| Cards that open a prebuilt journey in the app (the routing form of a system action) | Built |
| Calls to other services through a broker that shows the model only declared fields | Built |
| Customer services context: a short note built ahead of time from service data approved for AI use, sealed, rebuilt on change, forgotten on erasure | Built |
| Judge model different from the answering model (built for offline evaluation before release; a per-turn check with tier thresholds is on the roadmap) | Partial |
| Redaction on the device, token vault, small NER model | Roadmap |
| Action handler that resolves surrogates and calls a business API on the device | Roadmap |
| Risk tiers with per-tier thresholds and fallbacks | Roadmap |
| Long-term memory with a memory view (built on the server, sealed with a key held for the customer; on the device is the target, see below) | Partial |

Table: Implementation status in CareVoiceOS, December 2026 \label{tbl:arch-status}

As the product is the first implementation of this reference design, three of its differences from the design need explaining.

*Redaction.* Redaction on the device is part of the architecture. Today the product implements the second layer of P2, which is the pass on the server. Until the device layer is built, the customer's text reaches the backend as written, and is masked there before any model call. Experiment A evaluates the device layer.

*Long-term memory.* In the design, memory derived from conversation is customer edge context and lives on the device. The product has taken a different route for now, where long-term memory items are kept on the server, sealed with a key held for that customer, so that they follow the customer across devices. The customer can see and delete them in a memory view, and switching memory off deletes them all. This gives up the device's custody of the items in exchange for continuity across devices, and Section \ref{sec:memory-cross-device} discusses that choice. Anything the customer wants kept as a service record is still saved explicitly as a preference in a service, where it becomes service data like any other (P8).

*Context built on the backend.* The short note the product builds from profile and service data approved for AI use is the customer services context. It is outside R1, which concerns the edge context, and is covered by R10.
