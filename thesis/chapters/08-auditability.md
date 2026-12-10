# Auditability and Compliance Evidence {#sec:audit}

This chapter sets out how the architecture can show what it did without keeping what was said. It addresses tension T4 and requirement R6. Section \ref{sec:audit-questions} starts from the questions an organisation must be able to answer. Section \ref{sec:audit-separation} separates the records kept for evidence from those kept for engineering. Section \ref{sec:audit-schema} defines the turn record and Section \ref{sec:audit-governance} the record of governance decisions. Section \ref{sec:audit-hashes} explains what the hashes in a turn record can and cannot prove, and Section \ref{sec:audit-integrity} how the records are protected from change. Section \ref{sec:audit-regulators} shows how the two claims the design makes, that conversation is not retained and that every decision is traceable, are evidenced. Section \ref{sec:audit-deletion} deals with erasure, and Section \ref{sec:audit-limits} with the limits.

## The questions that must be answerable {#sec:audit-questions}

The usual way to make an assistant auditable is to keep its conversations. If something goes wrong, someone reads the transcript. This design rejects this path (R1), so it has to be clear about what an audit is for. Table 8.1 lists the questions a complaint handler, an internal auditor or a regulator is likely to ask, and whether each can be answered without the transcript.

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

Everything about *how the system behaved* can be answered from records that hold no conversation. Only the words themselves cannot, and they are held by the person they belong to. The rest of the chapter builds on that division.

## Two kinds of record, kept apart {#sec:audit-separation}

Engineers and auditors both want records of what a system did, and it is tempting to serve both from one store. The design keeps two, because their purposes affects the architecture and data auditability in opposite directions.

| | Observability traces | Audit records |
|---|---|---|
| Purpose | Finding and fixing faults; evaluating quality | Evidence of what was decided and why |
| Readers | Engineers | Auditors, complaint handlers, the regulator |
| Content | Timings, token counts, steps taken, masked payloads | Identifiers, versions, outcomes, reason codes, hashes |
| Retention | Short: days or weeks | The audit period: commonly years |
| Can it be changed? | Yes; it is working data | No; append-only |

A single store fails one purpose or the other. Kept for years, engineering traces become a long-lived copy of whatever payloads they hold, which is what R1 forbids. Kept for days, or open to routine editing, they are no evidence at all.

Traces deserve particular care, because they are the most likely place for conversation to be retained by accident. A tracing tool such as Langfuse [@langfuse] is built to capture the inputs and outputs of model calls. In this design the payloads it receives are already tokenised, it is configured not to capture message text, its retention is short, and it is included in the checks of Section \ref{sec:audit-regulators}.

## The turn record {#sec:audit-schema}

For every turn, whatever its outcome, the backend writes one record. Table 8.2 lists its fields.

| Field | Holds | Why |
|---|---|---|
| Turn and session identifiers | Random identifiers | Tie the events of one turn, and the turns of one chat, together |
| Customer reference | A pseudonymous reference, not the customer's name or number | Lets the organisation find a customer's records when it must |
| Time | When the turn was handled | Ordering; matching to a complaint |
| Route and tier | The kind of request and the risk tier assigned, with the signals that set it | Shows the request was treated at the right level (Section \ref{sec:og-assign}) |
| Execution | Answered, system action, model-executed tool, fallback step, hand-over, or declined | What actually happened |
| Sources | Identifiers and versions of the approved passages used | What the answer was based on |
| Slots | Identifiers of the facts and values filled in, never the values | Which figures were shown |
| Tools | Which approved tool or action, and which declared fields were returned | What business data was touched |
| Context references | Which version of the customer services context was used; which memory items, by identifier | What the model was given, without its text |
| Redaction counts | Entities tokenised on the device and caught by the second pass, by type | Whether the boundary held (Section \ref{sec:pii-second-pass}) |
| Evaluator outcomes | Each deterministic check and its reason code; the judge's verdicts and score; the threshold applied | Why the answer was accepted or not |
| Versions | The answering model, the judge, the prompts, and the policy version | Which rules and models decided |
| Hashes | A keyed hash of the tokenised question and of the answer as sent | Lets a copy be verified later (Section \ref{sec:audit-hashes}) |
| Outcome and feedback | Final outcome; the customer's rating and reason code, if given | Result |

*What is deliberately absent.* The record holds no message text, no answer text, no summary, no memory item, no tool result, no value of any slot, and no surrogate mapping. Every field is an identifier, a version, a count, a code or a hash. A person reading the whole audit store learns how the assistant behaved, and nothing about what a customer said or saved.

*Reason codes carry the explanation.* A check that fails records *why* in a fixed vocabulary: an uncited statement, a number outside a slot, an unissued surrogate, a criterion the judge marked *no*. This is what makes a decision explainable after the event. The explanation is not a narrative written by a model; it is the list of rules and criteria that were applied and what each returned.

## The governance log {#sec:audit-governance}

A turn record says which policy version decided. That is only useful if the policy itself has a history. The second audit record is therefore a log of the decisions people make about the system:

- approval, change and withdrawal of knowledge articles and facts, with the approver for clinical and financial content;
- changes to redaction rules;
- changes to tier rules, criteria and thresholds, and to the risk limits behind them;
- an acceptance of a measured residual risk above a limit, and the setting of a tier's generative switch (Section \ref{sec:og-threshold});
- changes of model, judge or prompt, with the calibration result that supported the change;
- approvals of service data for AI use (R10), and their withdrawal;
- erasure requests and their completion.

Each entry records who decided, in what role, when, and what changed from which version to which. The person who asks for a change and the person who approves it are different people.

Together the two records answer the question an auditor actually asks, which is rarely "what happened in this turn?" alone. It is "what happened, under which rules, and who decided those rules?" The turn record answers the first part and points to the second.

## What the hashes prove {#sec:audit-hashes}

The turn record holds a hash of the question and of the answer. It is worth being definitive about what that achieves.

*A hash proves nothing alone.* It is a one way fingerprint. It is not reversible and cannot be turned back into the text, and looking at it tells an auditor nothing about what was said. It becomes evidence only when someone presents a text and asks whether it matches.

*Who can present the text.* The customer. The chat is on their device, in the form it was exchanged. If a customer disputes an answer ("the assistant told me this was covered"), they can show their copy. The organisation recomputes the hash of that copy and compares it with the turn record. A match shows that this is the answer the system sent at that time, under the versions recorded. A mismatch shows the copy has been altered or does not belong to that turn. The evidence is held by the customer and verified by the organisation, and neither can fabricate it without the other.

*Why the hash is keyed.* A plain hash of a short text can be reversed by trying likely inputs: there are not many ways to ask about physiotherapy cover. The design uses a keyed hash, computed with a secret key that is held separately from the audit store and is not available to those who can read it. Without the key, the fingerprints cannot be tested against guesses. The key is managed and rotated like any other secret, and the key version is recorded so that old records remain verifiable.

*What is hashed.* The question is hashed in its tokenised form, so the fingerprint is of text that already carries no identifiers. The answer is hashed as sent to the device, with figures filled in and surrogates not yet restored.

*The limit.* Verification depends on the customer still having the chat. Once they start a new chat or lose the device, their copy is gone, and the hash can no longer be matched to anything. The turn record still shows everything in Table 8.1 except the original written text.

## Integrity of the records {#sec:audit-integrity}

Evidence is only as good as the assurance that it has not been changed. Four measures protect the audit records.

*Append-only.* Records are written once. There is no operation to edit or delete a single record. This is guaranteed on the functional level. Obviously with absolute infrastructure level control, written or delete permission is always possible to the data store. We assume operational governance protects against that in such enterprise oriented systems.

*Chained.* Each entry in the governance log includes a hash of the entry before it, so that removing or altering an entry breaks the chain from that point on and is detectable. The same technique can be applied to turn records in batches, by recording a hash over each period's records in the governance log.

*Separated access.* Those who operate the assistant cannot write to the audit store except through the pipeline, and those who read it for audit cannot change the assistant. The hashing key is held by neither.

*Independent time.* Records are stamped from a trusted clock on the server against a single point of reference and not from the device.

These measures protect against quiet alteration. They do not protect against an operator who changes the pipeline so that it writes false records from then on. That is a matter for change control and independent review, which the governance log supports by recording every change of version.

## Demonstrating compliance {#sec:audit-regulators}

The design makes two claims to a regulator. They need different kinds of evidence.

**Claim 1: every decision is traceable.** This is shown positively, by the records themselves. For any turn the organisation can produce what Table 8.1 lists. This is the kind of record-keeping regulators ask of AI systems used in consequential settings: automatic recording of events over the system's life [@euaiact2024, Art. 12], and the continuous monitoring and accountability the HKMA expects of generative AI in customer-facing use [@hkma-genai2024].

**Claim 2: conversation is not retained.** This is a claim that something is absent, and absence cannot be shown by producing a record. It is shown by four things together.

1. *The design.* There is no store for conversation in the architecture, and the data inventory of the service lists every record it keeps. Conversation is not among them.
2. *The schema.* The turn record has no field that can hold text (Section \ref{sec:audit-schema}).
3. *A planted-marker test.* Test conversations containing unique marker strings are sent through the live system. Every backend store, log, trace and backup is then searched for the markers. Finding none is direct evidence that nothing conversational persists; finding one locates the fault. This test is repeatable, can be run by an independent party, and is the test behind the criterion for H1 that no conversational content is found in any backend store or log (Section \ref{sec:rq-criteria}).
4. *The leak count.* The second redaction pass counts identifiers that reached the server (Section \ref{sec:pii-second-pass}). A regulator can see how often the first layer failed.

Table 8.3 maps the expectations reviewed in Section \ref{sec:bg-regulation} to the evidence.

| Expectation | Evidence |
|---|---|
| Keep personal data no longer than needed | No conversation store; planted-marker test; short trace retention |
| Erase on request | Erasure entry in the governance log; key destruction (Section \ref{sec:audit-deletion}) |
| Minimise personal data given to AI models | Redaction counts; declared tool fields; services context built from approved items only |
| Monitor output | Evaluator outcomes per turn; acceptance and fallback rates per tier |
| Keep a person in control | Content approvals; hand-overs recorded as outcomes; owners of thresholds and limits |
| Be able to explain a decision | Reason codes; versions; source references |

## Erasure and the audit record {#sec:audit-deletion}

When a customer requests for memory or context related to conversation or any other parts of the application to be erased, Section \ref{sec:memory-lifecycle} described what happens to the edge context: the device clears it, and the backend destroys the customer's key so that no sealed context can be opened again. The services context is erased under the organisation's existing process for service data (R10). That leaves the audit records.

*What they contain.* No conversation. They do contain a pseudonymous reference to the customer, and while that reference can be linked back to a person, the records are personal data.

*The tension.* An erasure request asks that personal data be removed. Record-keeping duties ask that evidence of how a regulated service behaved be kept. Both are legitimate, and which prevails for a given record is a legal question that depends on the jurisdiction and the sector.

*What the design provides.* The link between the pseudonymous reference and the customer is held in one place, separately from the audit store. This gives the organisation two options, to be chosen on legal advice:

- **Keep the link** for as long as a duty to keep records applies, and remove it when that period ends.
- **Remove the link** at erasure. The turn records remain, and still show how the system behaved, but can no longer be attributed to anyone.

In either case the erasure itself is recorded in the governance log: that a request was received, what was done, and when. The record of an erasure holds no more than is needed to show it happened.

Because the audit records never held conversation, the difficult case found in systems that keep transcripts, where the evidence *is* the personal data, does not arise in the same form. What remains to be decided is only how long a reference stays linkable.

## Limitations {#sec:audit-limits}

The approach in this chapter gives an organisation a great deal of evidence about how its assistant behaved. It also has limits, and each of them follows from the decision not to keep conversation. They are set out here so that an organisation adopting the design knows what it gives up.

**The organisation never retains the original text.** The audit records show how the system handled a turn, but not what was written in it. In most complaints this is enough, because the dispute is about whether the right sources and checks were applied. Some complaints, however, turn on the exact wording of an answer: a customer says the assistant told them a treatment was covered, and the question is what precisely it said. That can be settled only if the customer still has the conversation on their device and is willing to show it (Section \ref{sec:audit-hashes}). If they have started a new chat, signed out or lost the device, the wording is gone. The organisation can then show which approved passages and values the answer was built from, which checks it passed and under which versions, and from these a reviewer can form a good view of what the answer must have said. It cannot produce the answer itself.

**The absence of conversation is evidenced, not proved.** The planted-marker test of Section \ref{sec:audit-regulators} is strong evidence for every store it searches: if the markers are not there, the conversation that carried them is not there either. But a test can only search the places someone thought to include. A log added by a later change, a diagnostic file written by a library, or a backup made by the hosting platform could hold text and escape the search if nobody knew it existed. The claim that nothing is retained is therefore only as complete as the inventory of places where data can be written. Keeping that inventory current, and running the test again after every change to the infrastructure, is part of operating the design and not a one-off exercise.

**The records are written by the system they describe.** The integrity measures of Section \ref{sec:audit-integrity} make it possible to detect a record that has been altered or removed after it was written. They say nothing about whether the record was true when it was written. If the pipeline has a fault, it may record that a check ran when it did not; if someone with the ability to change the pipeline acted in bad faith, it could be made to write false records from then on. Protection against this lies outside the records themselves: in controlled changes to the pipeline, each of which appears in the governance log, in tests that confirm the recorded outcomes match what the pipeline actually did, and in periodic review by people independent of the team that runs it.

**The audit records are still personal data.** Removing conversation from the records does not remove the customer from them. Each turn record carries a pseudonymous reference, and for as long as that reference can be linked back to a person, the record is personal data: it shows that a particular customer asked something in a particular category at a particular time. A record that a customer made a Tier 3 request about a clinical topic reveals something about them even without a word of what they said. The audit store therefore needs the same protection, access control and retention rules as other personal data the organisation holds, and Section \ref{sec:audit-deletion} applies to it.

**Quality can be monitored only indirectly.** In a system that keeps transcripts, a reviewer can read a sample of last week's answers and judge whether they were good. That is not possible here, as Section \ref{sec:og-limits} noted. The audit records show, for every turn, which checks ran and what each concluded, which is more systematic than sampling. What they cannot show is whether the checks themselves were right: an answer that every evaluator accepted, and that was nevertheless wrong, leaves a record that looks the same as a correct one. The design relies on other means to find such cases: calibration against labelled test sets before any change goes live, scripted test conversations run continuously against the live system, and the complaints and feedback customers send. These are real safeguards, but they are a weaker form of oversight than reading what was actually said, and an organisation should weigh that against the privacy it gains.
