# Auditability and Compliance Evidence {#sec:audit}

This chapter sets out how the architecture can show what it did without keeping what was said, which addresses tension T4 and requirement R6. It starts from the questions an organization must be able to answer (Section \ref{sec:audit-questions}), and separates the records kept for evidence from those kept for engineering (Section \ref{sec:audit-separation}). It then defines the turn record (Section \ref{sec:audit-schema}) and the record of governance decisions (Section \ref{sec:audit-governance}), explains what the hashes in a turn record can and cannot prove (Section \ref{sec:audit-hashes}), and how the records are protected from change (Section \ref{sec:audit-integrity}). With these in place, Section \ref{sec:audit-regulators} shows how the design's two claims, that conversation is not retained and that every decision is traceable, are evidenced, Section \ref{sec:audit-deletion} deals with erasure, and Section \ref{sec:audit-limits} with the limits.

## The questions that must be answerable {#sec:audit-questions}

The usual way to make an assistant auditable is to keep its conversations, so that someone can read the transcript when something goes wrong. This design does not take that path (R1), so it has to be clear about what an audit is for. Table \ref{tbl:audit-questions} lists the questions a complaint handler, an internal auditor or a regulator is likely to ask, and whether each can be answered without the transcript.

| Question | Answerable without the conversation? | From |
|---|---|---|
| Did the assistant handle this customer's request at this time? | Yes | Turn record |
| What kind of request was it, and how risky was it judged to be? | Yes | Route and tier |
| Which approved sources and values did the answer draw on, in which versions? | Yes | Source and slot references |
| Which model, prompt and rules produced and checked it? | Yes | Model and policy versions |
| Which checks ran, and what did each conclude? | Yes | Evaluator outcomes and reason codes |
| Was the answer shown, replaced, handed over or declined? | Yes | Outcome and fallback |
| Was personal data found where it should not have been? | Yes | Redaction and leak counts |
| Who approved the content and the thresholds in force at the time? | Yes | Governance log |
| What exactly did the customer write, and what exactly did the assistant reply? | No, unless the customer provides their copy | The customer's device |

Table: Audit questions, and whether each can be answered without the conversation \label{tbl:audit-questions}

So everything about *how the system behaved* can be answered from records that hold no conversation, and only the words themselves cannot, as they are held by the customer they belong to. The rest of the chapter builds on this division.

## Two kinds of record, kept apart {#sec:audit-separation}

Engineers and auditors both want records of what a system did, and serving both from one store may seem convenient. However, the design keeps two stores (Table \ref{tbl:audit-stores}), as their purposes pull the architecture and the data in opposite directions.

| | Observability traces | Audit records |
|---|---|---|
| Purpose | Finding and fixing faults; evaluating quality | Evidence of what was decided and why |
| Readers | Engineers | Auditors, complaint handlers, the regulator |
| Content | Timings, token counts, steps taken, masked inputs and outputs | Identifiers, versions, outcomes, reason codes, hashes |
| Retention | Short: days or weeks | The audit period: commonly years |
| Can it be changed? | Yes; it is working data | No; append-only |

Table: Observability traces and audit records compared \label{tbl:audit-stores}

With a single store, one of the two purposes is always missed. If engineering traces are kept for years, they become a long-lived copy of whatever payloads they hold, which R1 forbids. If they are kept for days, or open to routine editing, they cannot serve as evidence.

Traces need the most care, as they are the most likely place for conversation to be retained by accident. A tracing tool such as Langfuse [@langfuse] is built to capture the inputs and outputs of model calls. In this design the payloads it receives are already tokenized, it is configured not to capture message text, its retention is short, and it is included in the checks of Section \ref{sec:audit-regulators}. However, the non-retention test showed that this is not enough when content capture is switched on for debugging, as model outputs that repeated what the customer wrote were then kept as written (Section \ref{sec:exp-b}). Therefore the masking has to cover what the model writes back, as well as what it is sent.

## The turn record {#sec:audit-schema}

For every turn, whatever its outcome, the backend writes one record, with the fields listed in Table \ref{tbl:audit-turn-record}.

| Field | Holds | Why |
|---|---|---|
| Turn and session identifiers | Random identifiers | Tie the events of one turn, and the turns of one chat, together |
| Customer reference | A pseudonymous reference, not the customer's name or number | Lets the organization find a customer's records when it must |
| Time | When the turn was handled | Ordering; matching to a complaint |
| Route and tier | The kind of request and the risk tier assigned, with the signals that set it | Shows the request was treated at the right level (Section \ref{sec:og-assign}) |
| Execution | Answered, system action, model-executed tool, fallback step, hand-over, or declined | What actually happened |
| Sources | Identifiers and versions of the approved passages used | What the answer was based on |
| Slots | Identifiers of the facts and values filled in, never the values | Which figures were shown |
| Tools | Which approved tool or action, and which declared fields were returned | What business data was touched |
| Context references | Which version of the customer services context was used; which memory items, by identifier | What the model was given, without its text |
| Redaction counts | Entities tokenized on the device and caught by the second pass, by type | Whether the boundary held (Section \ref{sec:pii-second-pass}) |
| Evaluator outcomes | Each deterministic check and its reason code; the judge's verdicts and score; the threshold applied | Why the answer was accepted or not |
| Versions | The answering model, the judge, the prompts, and the policy version | Which rules and models decided |
| Hashes | A keyed hash of the tokenized question and of the answer as sent | Lets a copy be verified later (Section \ref{sec:audit-hashes}) |
| Outcome and feedback | Final outcome; the customer's rating and reason code, if given | Result |

Table: Fields of the turn record \label{tbl:audit-turn-record}

*What is deliberately absent.* The record holds no message text, no answer text, no summary, no memory item, no tool result, no value of any slot, and no surrogate mapping. Every field is an identifier, a version, a count, a code or a hash. So a person reading the whole audit store can learn how the assistant behaved, but nothing about what a customer said or saved.

*Reason codes carry the explanation.* A check that fails records *why* in a fixed vocabulary: an uncited statement, a number outside a slot, an unissued surrogate, a criterion the judge marked *no*. This is what makes a decision explainable after the event, as the explanation is the list of rules and criteria that were applied and what each returned, instead of a narrative written by a model.

## The governance log {#sec:audit-governance}

A turn record says which policy version decided, which is only useful if the policy itself has a history. The second audit record is therefore a log of the decisions people make about the system:

- approval, change and withdrawal of knowledge articles and facts, with the approver for clinical and financial content;
- changes to redaction rules;
- changes to tier rules, criteria and thresholds, and to the risk limits behind them;
- an acceptance of a measured residual risk above a limit, and the setting of a tier's generative switch (Section \ref{sec:og-threshold});
- changes of model, judge or prompt, with the calibration result that supported the change;
- approvals of service data for AI use (R10), and their withdrawal;
- erasure requests and their completion.

Each entry records who decided, in what role, when, and what changed from which version to which. The person who asks for a change and the person who approves it are different people.

An auditor rarely asks only "what happened in this turn?", and usually also asks under which rules, and who decided those rules. Together the two records answer this, where the turn record answers the first part and points to the governance log for the rest.

## What the hashes prove {#sec:audit-hashes}

The turn record holds a hash of the question and of the answer, and it is worth being clear about what that achieves.

*A hash proves nothing alone.* It is a one-way fingerprint that cannot be turned back into the text, so looking at it tells an auditor nothing about what was said. It only becomes evidence when someone presents a text and asks whether it matches.

*Who can present the text.* Only the customer can, as the chat is on their device, in the form it was exchanged. If a customer disputes an answer ("the assistant told me this was covered"), they can show their copy, and the organization recomputes the hash of that copy and compares it with the turn record. A match shows that this is the answer the system sent at that time, under the versions recorded, while a mismatch shows that the copy has been altered or does not belong to that turn. As the evidence is held by the customer and verified by the organization, neither can fabricate it without the other.

*Why the hash is keyed.* A plain hash of a short text can be reversed by trying likely inputs, as there are not many ways to ask about physiotherapy cover. The design therefore uses a keyed hash, computed with a secret key that is held separately from the audit store and is not available to those who can read it, so without the key the fingerprints cannot be tested against guesses. The key is managed and rotated like any other secret, and the key version is recorded so that old records remain verifiable.

In the case product the hash is shortened and computed without a key. The non-retention test found all 42 hashes of the questions and answers it sent in the turn records, as designed, but also showed that a short, predictable message could be confirmed by hashing a guess (Section \ref{sec:exp-b}). Keying the hash keeps its purpose and closes this gap.

*What is hashed.* The question is hashed in its tokenized form, so the fingerprint is of text that already carries no identifiers. The answer is hashed as sent to the device, with figures filled in and surrogates not yet restored.

*The limit.* Verification depends on the customer still having the chat. Once they start a new chat or lose the device, their copy is gone, and the hash can no longer be matched to anything, although the turn record still shows everything in Table \ref{tbl:audit-questions} except the text itself.

## Integrity of the records {#sec:audit-integrity}

Evidence is only useful if there is assurance that it has not been changed, and the following measures protect the audit records.

*Append-only.* Records are written once, and there is no operation to edit or delete a single record. This is guaranteed at the application level. Obviously, with full control of the infrastructure, writing to or deleting from the data store is always possible, and the design assumes that operational governance protects against that in such enterprise-oriented systems.

*Chained.* Each entry in the governance log includes a hash of the entry before it, so that removing or altering an entry breaks the chain from that point on and is detectable. The same technique can be applied to turn records in batches, by recording a hash over each period's records in the governance log.

*Separated access.* Those who operate the assistant cannot write to the audit store except through the pipeline, and those who read it for audit cannot change the assistant. The hashing key is held by neither.

*Independent time.* Records are stamped from a single trusted reference clock on the server, and not from the device.

These measures protect against quiet alteration, however they do not protect against an operator who changes the pipeline so that it writes false records from then on. That is a matter for change control and independent review, which the governance log supports by recording every change of version.

## Demonstrating compliance {#sec:audit-regulators}

The design makes two claims to a regulator, and each needs a different kind of evidence.

**Claim 1: every decision is traceable.** This is shown directly by the records themselves, as for any turn the organization can produce what Table \ref{tbl:audit-questions} lists. This is the kind of record-keeping regulators ask of AI systems used in consequential settings: automatic recording of events over the system's life [@euaiact2024, Art. 12], and the continuous monitoring and accountability the HKMA expects of generative AI in customer-facing use [@hkma-genai2024].

**Claim 2: conversation is not retained.** This is a claim that something is absent, which cannot be shown by producing a record. Instead it is shown by the following together.

1. *The design.* There is no store for conversation in the architecture, and the data inventory of the service lists every record it keeps, none of which is conversation.
2. *The schema.* The turn record has no field that can hold text (Section \ref{sec:audit-schema}).
3. *A planted-marker test.* Test conversations containing unique marker strings are sent through the live system. Every backend store, log and trace, and every backup where the deployment has them, is then searched for the markers. If none is found, this is direct evidence that nothing conversational persists, and if one is found, it shows where the fault is. The test is repeatable, can be run by an independent party, and is the test behind the criterion for H1 that no conversational content is found in any backend store or log (Section \ref{sec:rq-criteria}). In this thesis it was run by the author on a local deployment, which has no backups or managed logs (Chapter \ref{sec:threats}).
4. *The leak count.* The second redaction pass counts identifiers that reached the server (Section \ref{sec:pii-second-pass}), so a regulator can see how often the first layer failed.

Table \ref{tbl:audit-evidence} maps the expectations reviewed in Section \ref{sec:bg-regulation} to the evidence.

| Expectation | Evidence |
|---|---|
| Keep personal data no longer than needed | No conversation store; planted-marker test; short trace retention |
| Erase on request | Erasure entry in the governance log; key destruction (Section \ref{sec:audit-deletion}) |
| Minimize personal data given to AI models | Redaction counts; declared tool fields; services context built from approved items only |
| Monitor output | Evaluator outcomes per turn; acceptance and fallback rates per tier |
| Keep a person in control | Content approvals; hand-overs recorded as outcomes; owners of thresholds and limits |
| Be able to explain a decision | Reason codes; versions; source references |

Table: Regulatory expectations and the evidence the design provides \label{tbl:audit-evidence}

## Erasure and the audit record {#sec:audit-deletion}

When a customer asks for their memory, the context of a conversation or any other part of the application to be erased, the device clears the edge context, and the backend destroys the customer's key so that no sealed context can be opened again (Section \ref{sec:memory-lifecycle}). In the case product, the long-term memory items kept on the server are deleted as well, and as they are sealed with the same key, they could not be read again in any case (Section \ref{sec:memory-cross-device}). The services context is erased under the organization's existing process for service data (R10), which leaves the audit records.

*What they contain.* The audit records contain no conversation, however they do contain a pseudonymous reference to the customer, and as long as that reference can be linked back to a person, the records are personal data.

*The tension.* An erasure request asks for personal data to be removed, while record-keeping duties ask for evidence of how a regulated service behaved to be kept. Both are legitimate, and which one prevails for a given record is a legal question that depends on the jurisdiction and the sector.

*What the design provides.* The link between the pseudonymous reference and the customer is held in one place, separately from the audit store. This gives the organization two options, to be chosen on legal advice:

- **Keep the link** for as long as a duty to keep records applies, and remove it when that period ends.
- **Remove the link** at erasure. The turn records remain, and still show how the system behaved, but can no longer be attributed to anyone.

In either case the erasure itself is recorded in the governance log, i.e. that a request was received, what was done, and when, with no more than is needed to show it happened.

As the audit records never held conversation, the difficult case found in systems that keep transcripts, where the evidence *is* the personal data, does not arise in the same form, and the only thing left to decide is how long a reference stays linkable.

## Limitations {#sec:audit-limits}

The approach in this chapter gives an organization a great deal of evidence about how its assistant behaved. However, it also has limits, which follow from the decision not to keep conversation, and an organization adopting the design should know what it gives up.

**The organization never retains the original text.** The audit records show how the system handled a turn, but not what was written in it. In most complaints this is enough, as the dispute is about whether the right sources and checks were applied. However, when a complaint turns on the exact wording of an answer, as in the example of Section \ref{sec:audit-hashes}, it can only be settled if the customer still has the conversation and is willing to show it. Otherwise, the organization can show which approved passages and values the answer was built from, which checks it passed and under which versions, from which a reviewer can form a good view of what the answer must have said, but not the answer itself.

**The absence of conversation can be evidenced, but not proved.** The planted-marker test of Section \ref{sec:audit-regulators} is strong evidence for every store it searches, as if the markers are not there, the conversation that carried them is not there either. However, a test can only search the places someone thought to include. A log added by a later change, a diagnostic file written by a library, or a backup made by the hosting platform could hold text and escape the search if nobody knew it existed. The claim that nothing is retained is therefore only as complete as the inventory of places where data can be written. Keeping that inventory current, and running the test again after every change to the infrastructure, is therefore an ongoing part of operating the design.

**The records are written by the system they describe.** The integrity measures of Section \ref{sec:audit-integrity} make it possible to detect a record that has been altered or removed after it was written. However, they say nothing about whether the record was true when it was written. If the pipeline has a fault, it may record that a check ran when it did not, and if someone with the ability to change the pipeline acted in bad faith, it could be made to write false records from then on. Protection against this lies outside the records themselves, in controlled changes to the pipeline, each of which appears in the governance log, in tests that confirm the recorded outcomes match what the pipeline actually did, and in periodic review by people independent of the team that runs it.

**The audit records are still personal data.** Removing conversation from the records does not remove the customer from them. Each turn record carries a pseudonymous reference, and for as long as that reference can be linked back to a person, the record is personal data, as it shows when a customer asked something and in which category. A record that a customer made a Tier 3 request about a clinical topic reveals something about them even without a word of what they said. The audit store therefore needs the same protection, access control and retention rules as other personal data the organization holds, and Section \ref{sec:audit-deletion} applies to it.

**Quality can be monitored only indirectly.** In a system that keeps transcripts, a reviewer can read a sample of last week's answers and judge whether they were good. That is not possible here, as Section \ref{sec:og-limits} noted. The audit records show, for every turn, which checks ran and what each concluded, which is more systematic than sampling. However, they cannot show whether the checks themselves were right, as an answer that every evaluator accepted but was nevertheless wrong leaves a record that looks the same as a correct one. The design relies on other means to find such cases, i.e. calibration against labeled test sets before any change goes live, scripted test conversations run continuously against the live system, and the complaints and feedback customers send. These are real safeguards, although weaker than reading what was actually said, and an organization should weigh that against the privacy it gains.
