# Case Applications {#sec:cases}

This chapter applies the architecture to a real product, and then considers how far it can be carried to other regulated sectors. It introduces the primary case, CareVoiceOS (Section \ref{sec:case-carevoice}), sets the product against the ten requirements (Section \ref{sec:case-requirements}), follows typical requests through it (Section \ref{sec:case-workflows}), and records what building it showed (Section \ref{sec:case-observations}). It then sketches retail banking and healthcare (Sections \ref{sec:case-banking} and \ref{sec:case-health}), and summarizes what carries over and what has to change (Section \ref{sec:case-carryover}).

## The primary case: CareVoiceOS {#sec:case-carevoice}

CareVoiceOS is a platform from The CareVoice Limited that an insurer embeds in its own customer app. It provides health and wellbeing services, a navigation component that guides a customer to the service or action that suits them, and a conversational concierge offered as one of those services. Each insurer runs its own deployment, so its customers' data stays within its own environment. PATH is the company's earlier iteration for guiding customers along clinical pathways, and the navigation component of CareVoiceOS grew out of it.

The concierge is the part this thesis is concerned with. It answers customers' questions about their plan and about everyday wellbeing, points them to the services in the app, and hands over to a person when that is the right outcome. Although the navigation component is not built to rely solely on AI and is not a chat program, it may send a supportive message to the customer with a recommendation or its reasoning, which goes through the same processing pipeline as an AI chat, as inference APIs are based on chat completion anyway.

*Relationship to this thesis.* The architecture of Chapter \ref{sec:architecture} was developed alongside the concierge, and the thesis is written as its reference design. Parts of the design run in the product today and parts are on its roadmap, as listed in Section \ref{sec:arch-case}, and this chapter states in each case whether a capability is built or intended.

*The two contexts in the product.* The division of Section \ref{sec:problem-setting} maps directly onto the product. The conversation with the concierge is kept on the customer's device, which is the customer edge context. The services a customer uses generate their own data, each under a declared data class with its own consent and retention rules, and the Data Compliance Officer (a data role in the product's governance features) approves which of it may be used by AI, which is the customer services context. In fact the two were governed separately in the product before this thesis gave them names.

## The product against the requirements {#sec:case-requirements}

Table \ref{tbl:case-requirements} sets the product, as of December 2026, against the requirements of Section \ref{sec:problem-requirements}.

| Req. | In the product today | Still to come |
|---|---|---|
| R1 Edge context not kept on the backend | Conversation is stored on the device only; the session context is sealed and carried by the device | Masking model outputs when content capture is switched on for debugging (Section \ref{sec:exp-b}) |
| R2 See and erase | *New chat* clears the conversation; destroying the customer's key makes sealed contexts unreadable; long-term memory items, kept on the server and sealed with the customer's key, can be seen and deleted in a memory view, and switching memory off deletes them all | Long-term memory held on the device |
| R3 Redaction before data leaves the device | Rules with check digits run on the server before any model call | Redaction on the device, the token vault and the model layer |
| R4 Useful, context-aware answers | Recent turns and a running summary; long-term memory items kept on the server; a short services context note | Long-term memory items held on the device |
| R5 Checks in proportion to risk | Safety rules before the model; answers only from approved knowledge; deterministic checks; hand-over to a person | Risk tiers, the per-turn judge and per-tier thresholds |
| R6 Traceable without the conversation | Turn records without text; a chained log of governance decisions | A keyed hash; verifying a customer's copy against a turn record |
| R7 Runs on ordinary devices | Not yet applicable: no model runs on the device | The device redactor, measured for the design in Experiments A and D (Sections \ref{sec:exp-a} and \ref{sec:exp-d}) |
| R8 No runtime per customer | One shared, stateless backend per insurer | — |
| R9 Tool use within the boundary | Cards that open prebuilt journeys; brokered calls that show the model only declared fields; figures as slots | The action handler on the device |
| R10 Services context under governance | Built from approved service data only; rebuilt on change; forgotten on erasure | — |

Table: CareVoiceOS against the requirements, December 2026 \label{tbl:case-requirements}

The table shows a clear pattern, where what concerns the backend, and what it must not keep, is largely built, while what moves work onto the device, and what grades answers by risk, is on the roadmap. This is also the order of dependency, as device redaction and risk tiers are the subjects of the experiments in Chapter \ref{sec:experiments}. The experiments have since measured both. The device redactor met its latency budget on two phones, while risk tiers did not bring any tier within its illustrative limit on the stress mix, and gained little coverage over a single threshold.

## Typical requests {#sec:case-workflows}

Table \ref{tbl:case-requests} shows how five typical requests are handled under the design.

| Request | Tier | How it is handled | What the model sees |
|---|---|---|---|
| "What is a deductible?" | 1 | Answered from approved knowledge | Approved passages |
| "Show me my policy" | 2 | A card opens the policy screen | Nothing about the policy |
| "How do I start a claim?" | 2 | A short explanation and a card into the claims journey | Approved passages |
| "How much physiotherapy do I have left?" | 3 | The limit is filled in as a slot; the balance is shown by a system action | A label for the limit; nothing about the balance |
| "I've had an accident and need to claim" | 3 (an incident, so the safety rules apply) | Safety rules run first; then the claims journey, and a person where the insurer requires it | The request, tokenized |

Table: Five typical requests under the design \label{tbl:case-requests}

The design is best seen in three of them.

*A general question.* "What is a deductible?" is the same for every customer. The concierge searches the insurer's approved knowledge, writes a short answer in the customer's language, and cites the article it used. If the insurer has published nothing on the subject, the concierge says it cannot help with that and offers the contact route, instead of answering from the model's general knowledge. All of this is built.

*A request to see something.* "Show me my policy" does not need a generated answer at all. The concierge replies with a card that opens the policy screen in the app. The policy details go from the insurer's system to the customer's screen, and are never routed through the model. In the product today the card opens a prebuilt journey, while resolving a policy number the customer typed, on the device, is on the roadmap.

*A question about the customer's own entitlement.* "How much physiotherapy do I have left?" combines a figure that is the same for everyone on the plan, the annual limit, with one that is the customer's own, the balance. The limit is held as an approved fact and filled into the answer as a slot, so the model writes the sentence without seeing the number. The balance is the customer's data and a Tier 3 value, so under the design it is shown by a system action. Until the insurer's claims system is connected, the product declines the balance and offers the contact route, which is the design's fallback working as intended.

## What building it showed {#sec:case-observations}

*Slots answered a common first objection.* A common first question about a generative assistant is whether it can state a wrong amount. Taking figures out of the model's hands answered that question before any discussion of thresholds, which made it easier to discuss the remaining risk. Experiment C supports this, as every seeded copy with a figure written out (1,039 of 1,039) was caught by the deterministic checks.

*The sealed context made a stateless backend practical.* Keeping no conversation on the server could have meant an assistant with no memory. However, letting the device carry a sealed context kept the conversation coherent without a conversation store, and without trusting the device with what the model would be told.

*Server-side redaction came first.* The rules, their check digits and the operator tools to manage them were built on the server, where they are easiest to test, and they are the same rules the device will run. The cost of this order is stated in Section \ref{sec:arch-case}, as until the device layer exists, the customer's text reaches the backend as written.

*Approving content once scaled better than reviewing answers.* Having a competent person approve clinical and financial articles before use kept the human review manageable, which would not be possible if every turn had to be reviewed.

*Declining is part of the design.* Some early testers read a decline as a failure. However, in a regulated service, an assistant that says it cannot help and offers a person is behaving correctly, and how often it does so is a useful measure for the insurer.

## Retail banking {#sec:case-banking}

This section and the next are reference sketches. They reason from the design, have not been implemented, and no production solution following them is known to the author.

A bank's assistant handles requests much like an insurer's: general questions about products, requests to see an account, and requests that touch money. In Hong Kong the HKMA's expectations for generative AI in customer-facing use apply directly [@hkma-genai2024], and where the assistant touches investment products, so does the SFC's treatment of recommendations and advice as a high-risk use [@sfc-genai2024].

*What stays the same.* The identifiers are, if anything, better suited to the rule layer: card numbers and account numbers have fixed formats and check digits. Balances and transactions are the customer's own values, so they are shown by system action and never generated. Fees and rates are approved facts filled in as slots. The two contexts apply unchanged, with the bank's core systems as the services context.

*What changes.* Firstly, more requests are Tier 3, as most of what a customer wants from a bank (e.g. a balance, a transfer or a disputed transaction) involves their own money. Hence the share of turns answered generatively will be lower than in insurance, and much of the assistant's value will come from routing the customer well. Secondly, a payment is an action with immediate effect, so the design's rule that the model only proposes an action matters more here. A transfer is completed in the bank's own authenticated journey, with its existing confirmation steps, and the assistant's part ends at opening it.

*Where it strains.* The design is under most strain with investment questions. The line between explaining a product and recommending it is the line the SFC draws, and a customer does not always phrase their question clearly on one side of it. The tier rule of Section \ref{sec:og-assign} places anything uncertain in Tier 3, which is the safe default, but a bank would need to test that boundary carefully.

## Healthcare {#sec:case-health}

A hospital or clinic assistant books appointments, answers questions about services, and is asked about symptoms. Health information is the most protected class of data in every regime reviewed in Section \ref{sec:bg-regulation}, and the HIPAA rule that only the minimum necessary information is used is the clearest statement of the principle [@hipaa-privacy].

*What stays the same.* As in insurance, keeping the conversation on the patient's device suits this setting well, because the conversation is the sensitive record. Appointment booking is Tier 2 and is handled as a system action into the booking journey, and safety rules that run before any model call, and hand-over to a person, are already central to the design.

*What changes.* The split between identifiers and content, on which Chapter \ref{sec:pii} relies, protects less. In insurance, removing the policy number and the name leaves a question about physiotherapy cover that says little about anyone. In healthcare, what remains after the identifiers are removed is the symptom itself, which is the sensitive part. Redaction still limits who can be linked to it, however the content the model must see is health data. As a result, the other controls carry more weight, i.e. a bounded context that expires, nothing conversational kept on the backend, and no retention at the inference service (which this thesis did not test). Long-term memory would stay off unless the patient chose otherwise.

*Where it strains.* Here the strain is with symptom questions. An assistant must not diagnose, and "what could this be?" is a request for exactly that. The design handles it with its scope criterion and its fallbacks, i.e. general information from approved clinical content, and a route to a clinician for anything specific to the patient. Whether that is useful enough to justify the assistant is a question for clinicians to answer, and is outside this thesis. A patient in distress is the most important case, and the rules that catch it must be the organization's responsibility, approved by its clinical owner.

## What carries over {#sec:case-carryover}

Table \ref{tbl:case-carryover} compares each element of the design across the three sectors.

| Element of the design | Insurance | Retail banking | Healthcare |
|---|---|---|---|
| Edge context on the device | As designed | As designed | As designed; more valuable here |
| Rules with check digits | Policy and identity numbers | Strong fit: cards and accounts | Patient and identity numbers |
| Identifier and content split | Works well | Works well | Weaker: the content is the sensitive data |
| Figures as slots | Limits, benefits | Fees, rates | Prices, opening hours |
| System actions | Policy, balance | Balances, transfers; essential | Booking; results, if offered |
| Risk tiers | A mix of all three | Mostly Tier 3 | Tier 3 for anything clinical |
| Approved content | Plan and benefit articles | Product terms | Clinical content, approved by clinicians |
| Audit without transcripts | As designed | As designed | As designed |

Table: Elements of the design across insurance, retail banking and healthcare \label{tbl:case-carryover}

The parts of the design that concern where data lives and what is recorded carry over without change. What differs between sectors is the mix of tiers and how much the identifier and content split achieves, which affects how much of the assistant's work can be generative, but does not change the architecture.

The sketches also expose the weaker points of the design, which the author accepts. The design is a proposition for how a governed chat assistant can be built in a regulated sector, tested on one case. It does not claim to be ready for every market, and the thesis discusses where it holds and where further work would be needed before it could be.
