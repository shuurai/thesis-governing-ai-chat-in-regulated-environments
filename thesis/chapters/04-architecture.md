# Proposed Architecture: Edge-First Compliant Chat Framework {#sec:architecture}

Chapter \ref{sec:problem} stated the problem as five tensions (T1–T5) and ten requirements (R1–R10). This chapter presents the architecture proposed to meet them. Section \ref{sec:arch-overview} gives the overall picture: where each kind of data lives and what may cross the egress boundary and the inference boundary. Section \ref{sec:arch-principles} sets out the design principles, one for each tension. Section \ref{sec:arch-components} describes the components, and Section \ref{sec:arch-flow} follows a single turn through them. Section \ref{sec:arch-requirements} maps the requirements to the components that meet them. Section \ref{sec:arch-case} states which parts are built in the case product and which are proposed. Chapters \ref{sec:pii} to \ref{sec:audit} then examine individual parts in depth.

## Overview {#sec:arch-overview}

![The proposed edge-first architecture. Three zones of decreasing trust are separated by the egress boundary and the inference boundary. Numbered flows show the scope in which data leaves each zone. The figure shows the proposed design; Section \ref{sec:arch-case} states which parts are built.](thesis/figures/architecture.pdf){#fig:architecture width=100%}

**Figure \ref{fig:architecture}** is drawn in `thesis/figures/architecture.tex`.

The architecture divides the system into three zones of decreasing trust: the customer's device, the organisation's backend, and LLM inference (Figure \ref{fig:architecture}). The device is the only place where conversational content exists in readable form after a turn has ended. The backend processes each turn and then keeps nothing conversational. The model sees only what the backend sends for a single inference, whether the organisation hosts it or an external service does.

Table 4.1 places the kinds of data from Section \ref{sec:problem-setting} in these zones.

| Context | Kind of data | Lives | Reaches the backend or the model as | Kept by the backend |
|---|---|---|---|---|
| Customer edge context | Conversational content | Device (readable chat) | Tokenised text, for the current turn only | No |
| Customer edge context | Session context and derived memory | Device (sealed session context; memory items) | A sealed, expiring context the device carries but cannot alter | No |
| Customer services context | Service records | Backend business systems | To the device directly, for display; to the model only as reduced fields or value slots | Yes, under existing rules |
| Customer services context | Services-derived context | Backend, sealed | To the model as a short, minimised note built from approved items | Yes, while approvals and consent hold |
| — | Audit evidence | Backend audit log | Written by the backend as hashes, identifiers and codes | Yes, without conversational content |

The design is a hybrid in the sense of Section \ref{sec:bg-architectures}. It keeps the model, the approved knowledge and the business tools on the server, where the organisation can govern them, and keeps the customer's words and what is remembered about them on the customer's own device.

## Core principles {#sec:arch-principles}

Eight principles shape the solution design. The first five answer the five tensions in order; the last three apply to all.

**P1. Memory stays with the customer (T1).** The readable conversation is stored only on the device. What the model needs from earlier turns get injected as a *sealed session context*: a bounded record of recent turns and a defined length summary for the entire chat session, sealed by transitional service, handed to the device, and sent back with the next message to the device for the user to see. The backend opens it for the turn and keeps no copy. Because it is bounded (a fixed number of turns and a size-limited summary) and expires, context cannot grow infinitely into a customer biography. Because it is sealed and bound to the customer and the session, the device cannot edit it, which closes a known prompt attack in which a forged "the assistant said" turn is used to steer the model. Because it is sealed with a key held for that customer, destroying the key makes every outstanding context unreadable at once, which gives erasure a precise technical meaning (R2).

**P2. Nothing identifying leaves unredacted (T2).** Detection and tokenisation run on the device, before the message is sent. The mapping from surrogate to value stays in a vault on the device for the life of the chat, and the assistant's reply is restored there. The backend runs the same detection again on whatever arrives. Under this design a detection on the server is not the normal case but a *leak*: evidence that the device missed something, counted by entity type and watched as a quality signal.

**P3. Risk decides how strict the checks are (T3).** Every request is assigned a risk tier, and every answer is checked. The tier decides which checks apply, how strict the acceptance threshold is, and what happens when an answer fails (Chapter \ref{sec:output-governance}).

**P4. Evidence without content (T4).** For every turn the backend writes an append-only record of what happened: the route taken, the tier, the tools and sources used with their versions, the rules and model versions that decided, the outcome, and hashes of the tokenised question and the final answer. It does not record the question or the answer in persistence.

**P5. The right executor for each tool (T5).** The model proposes; it does not hold the keys. Business data that only needs to be *shown* is fetched and displayed on the device as a system action. Business data the model must *reason over* reaches it through a gateway that passes only the fields declared as visible to the model.

**P6. Figures are filled in, never generated.** Amounts, limits, dates and other values that must be exactly right are not written by the model. Approved values are held as named facts. The model receives a labelled slot in place of the value ("physiotherapy annual limit") and writes its sentence around the slot. After the answer has passed its checks, the backend or the edge handler fills the slot with the approved value, formatted for the customer's locale. A check refuses any number the model writes on its own. The model therefore cannot misquote, round or add up a figure it never saw, and the same mechanism keeps customer-specific values out of its context. This is the primary way the design delivers deterministic correctness for the highest-risk content without scripting the whole reply with even 0.1% chance of outputing wrong numeric values.

**P7. Only approved content and approved tool chains run.** The model answers from knowledge the organisation has approved, with clinical and financial content approved by a person competent in that field before it can be used. The model can call only tools that are registered, switched on by the organisation, and approved for the data they touch.

**P8. Two contexts, one explicit bridge.** The customer edge context stays on the device (P1). The customer services context stays on the backend, under the governance of the services that own the data. Nothing moves from the first to the second unless the customer does so explicitly through a service, such as submitting a claim or saving a preference; a conversation never becomes a service record on its own. In the other direction, the services context reaches the model only as a short note built ahead of time from items approved for AI use, minimised and with exact values as slots (P6).

**Session context: sealed** The customer can read the chat history and the long-term memory items (Chapter \ref{sec:memory}), and can erase both. The sealed context is not a separate record of the customer: it is a working copy derived entirely from the chat the customer can read, bounded, expiring and erased together with that chat. R2 (see and erase) is therefore met for everything the assistant remembers. The customer has the control right to clear all memory context stored on the edge device at any point in time by starting a new chat. Just clearing session is somewhat equivalent to starting a new chat.

## Components {#sec:arch-components}

*On the device*

- **Chat store.** The readable conversation, in the app's protected storage, for the signed-in customer. Cleared by *New chat*, expiry, sign-out or erasure.
- **Redactor.** Normalisation, rules with check digits, and a small NER model (Chapter \ref{sec:pii}).
- **Token vault.** Surrogate-to-value mapping for the current chat; the same value keeps the same surrogate across turns. Cleared with the chat.
- **Context carrier.** Holds the sealed session context between turns and returns it with each message.
- **Memory store and memory view.** Long-term memory items the customer can read and delete (Chapter \ref{sec:memory}).
- **Action handler.** Carries out system actions proposed by the model: resolves surrogates from the vault, calls the business API as the customer, and renders the result in a prebuilt screen. The principle P6 is also applicable for action handler on the device.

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

- **LLM inference.** A model endpoint, self-hosted or external, treated as honest but curious either way (Section \ref{sec:problem-scope}); an external service should offer no retention. It receives tokenised text, slots in place of values, and reduced tool results.
- **Observability.** Traces with masked payloads and short retention, separate from the audit log.
- **Explainability.** Explainability is provided through a combination of components and tactics including but not limited to Evaluators, Audit log, and application specific trails such as Decision trails for navigation or recommendation engines.

## The life of a turn {#sec:arch-flow}


![One turn through the proposed architecture. The two tool paths are optional and occur at different points: a model-executed tool before the answer is written (Path B), and a system action on the device after the reply arrives (Path A).](thesis/figures/turn-sequence.pdf){#fig:turn width=100%}

**Figure \ref{fig:turn}** is drawn in `thesis/figures/turn-sequence.tex`.

Figure \ref{fig:turn} shows the sequence; the steps below follow it.

Consider a customer who asks: *"Is physiotherapy covered under policy HK-482913, and how much is left this year?"*

1. **Device: redact.** The redactor replaces the policy number with `[POLICY_1]` and records the mapping in the vault. The message leaves the device as tokenised text, together with the sealed session context from the previous turn.
2. **Gateway: admit.** The gateway authenticates the customer and runs the second redaction pass. Finding nothing, it counts no leak.
3. **Pipeline: open and pre-check.** The sealed context is opened; an altered, expired or foreign context is refused and a new chat begins. Safety rules run on the message before any model is called. A crisis match ends the turn here with the approved safety message.
4. **Model: understand.** The first model call classifies the request: its route (here, a plan question plus a balance), its language, and a search query. Rules, not the model, then decide the final route and the **risk tier**; where signals disagree the higher tier applies.
5. **Pipeline: retrieve.** Approved knowledge is searched. Passages reach the model with slots in place of values, for example `[[F1: physiotherapy annual limit]]`. If nothing relevant and approved is found, the turn is declined with a way to reach a person; the model is not asked to improvise. The pipeline also adds the customer services context, where one exists and its approvals hold.
6. **Tool path, chosen by tier and kind of request (P5).**
   - *"How much is left"* depends on the customer's own claims, a Tier 3 value. **Path A, system action:** the model's answer proposes *show remaining physiotherapy benefit for `[POLICY_1]`*. The device resolves the surrogate, calls the policy API as the customer, and shows the balance in a prebuilt screen. The balance never reaches the model.
   - **Path B, model-executed tool:** where the answer must reason over the data, the tool gateway obtains the real argument through a channel that does not pass through the model, calls the API, and returns only the declared fields, with values as slots where they must be exact.
7. **Model: answer.** The second model call writes the reply from the passages, in the customer's language, using slots for figures and proposing any actions as structured items, not prose.
8. **Evaluators: check.** Deterministic checks run first: every claim cites an approved source, only the slots that were given are used, no other numbers appear, no personal data appears, forbidden statements are absent, the language is right. Then, according to the tier, the judge model scores the answer against its sources. If the answer fails, the tier's fallback applies (Section \ref{sec:og-fallbacks}).
9. **Pipeline: fill, seal, record.** Slots are filled with approved values. The session context is updated and sealed again. A turn record is written to the audit log.
10. **Device: restore and store.** The device restores surrogates in the reply, shows the answer and any action, and saves the turn in the chat store with the new sealed context.

Table 4.2 summarises how tier and kind of request select the executor.

| Tier | Kind of request | Executor | What the model sees |
|---|---|---|---|
| 1 Informational | General explanation | Model answers from approved knowledge | Passages; slots for any figures |
| 2 Action-routing | Open a journey, show a record | System action on the device | Nothing about the record |
| 3 Transactional | Customer-specific value to display | System action on the device | Nothing about the value |
| 3 Transactional | Answer that depends on reasoning over customer data | Model-executed tool through the gateway, stricter checks, human review where required | Declared fields only; exact values as slots |

## How the design meets the requirements {#sec:arch-requirements}

| Req. | Met by | Limits | Examined in | Tested by |
|---|---|---|---|---|
| R1 | Chat store on the device; sealed session context carried by the device; backend keeps no conversational content | The backend reads the context during each turn | Ch. \ref{sec:memory} | Exp. B |
| R2 | Memory view; *New chat*; destroying the customer's key makes all sealed contexts unreadable | The summary inside the sealed context is not itself shown, only the chat it is derived from; device backups must be handled | Ch. \ref{sec:memory} | — |
| R3 | Device redactor and vault; second pass with leak counting at the gateway | Lowers identifiability, does not remove it | Ch. \ref{sec:pii} | Exp. A |
| R4 | Bounded recent turns, running summary and memory items assembled per turn | Bounded context forgets older detail | Ch. \ref{sec:memory} | Exp. B |
| R5 | Tier assignment; deterministic checks; judge model; fallbacks; hand-over to a person; approval of clinical and financial content | Thresholds are organisation-specific | Ch. \ref{sec:output-governance} | Exp. C |
| R6 | Turn records with hashes, versions, tier, route and outcome | Hashes of short values need a keyed hash | Ch. \ref{sec:audit} | — |
| R7 | Small on-device model; rules first | Depends on device class | Ch. \ref{sec:pii} | Exp. A, D |
| R8 | Shared, stateless backend; per-customer state is a key and a device-held context | — | Ch. \ref{sec:discussion} | — |
| R9 | System actions; tool gateway with declared fields; value slots | Model cannot reason over what it never sees | Ch. \ref{sec:pii} | Exp. E |
| R10 | Services context built from approved service data only; explicit bridge between the two contexts (P8) | Relies on the organisation's data governance | Ch. \ref{sec:memory} | Outside the experiments |

R2, R6 and R8 are argued by design rather than measured. R10 concerns the customer services context, which is part of the design but outside the experimental scope of this thesis (Section \ref{sec:problem-scope}).

## Implementation status in CareVoiceOS Next {#sec:arch-case}

The architecture grew out of work on the conversational concierge of CareVoiceOS Next (v4.0), by The CareVoice Limited, and parts of it run there today. Other parts are proposed in this thesis and are not yet built. This thesis is written as the reference design for that product: where the two differ, the thesis states the target and Table 4.3 states the status, as of December 2026. Chapter \ref{sec:cases} describes the product and the case in full.

| Element | Status |
|---|---|
| Conversation kept on the device; none stored on the backend | Built |
| Sealed, bounded, expiring session context carried by the device | Built |
| Turn records without text (hashes, identifiers, codes) | Built |
| Two model calls (understand, answer) with rules deciding the route between them | Built |
| Safety rules before any model call; hand-over to a person | Built |
| Answers only from approved knowledge; clinical and financial content approved by a competent person | Built |
| Value slots: figures filled in after the check, never generated | Built |
| Deterministic answer checks (citations, slots, numbers, language, forbidden statements) | Built |
| Redaction on the server: normalisation, rules with check digits, rules by market that operators can edit | Built |
| Cards that open a prebuilt journey in the app (the routing form of a system action) | Built |
| Calls to other services through a broker that shows the model only declared fields | Built |
| Customer services context: a short note built ahead of time from service data approved for AI use, sealed, rebuilt on change, forgotten on erasure | Built |
| Judge model different from the answering model | Built for offline evaluation before release; **roadmap** as a per-turn check with tier thresholds |
| Redaction on the device, token vault, small NER model | **Roadmap** |
| Action handler that resolves surrogates and calls a business API on the device | **Roadmap** |
| Risk tiers with per-tier thresholds and fallbacks | **Roadmap** |
| Long-term memory on the device with a memory view | **Roadmap** |

Three points follow from treating this thesis as the reference design and the product as its first implementation.

*Redaction.* Redaction on the device is part of the architecture. The product today implements the second layer of P2, the pass on the server: until the device layer is built, the customer's text reaches the backend as written and is masked there before any model call. Experiment A evaluates the device layer.

*Long-term memory.* Memory derived from conversation is customer edge context and lives on the device. What a customer wants remembered across devices is saved explicitly as a preference in a service; it is then service data, visible to the customer and governed like any other (P8).

*Context built on the backend.* The short note the product builds from profile and service data approved for AI use is the customer services context. It is outside R1, which concerns the edge context, and is covered by R10.
