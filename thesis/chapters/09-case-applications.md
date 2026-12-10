# Case Applications {#sec:cases}

**[YOU WRITE]**

::: guide
**AI-assisted draft (2026-12-10), written from the author's Chapters 1–8. Rewrite each section in your own words, then delete these blocks.**

Three things to check as you rewrite:

1. *The description of the products is yours to write.* I have described CareVoiceOS Next from what earlier chapters and your abstract say. The one sentence on PATH is my reading and is marked **[CONFIRM]**; correct it.
2. *The observations in Section \ref{sec:case-observations} are claims about your experience.* I drafted them from the design decisions visible in the product. Keep only those you would stand behind, and add your own.
3. *The banking and healthcare sections are sketches.* They reason from the design, not from an implementation, and say so.

**Draft: chapter opening**

This chapter applies the architecture to a real product and then asks how far it carries to other regulated sectors. Section \ref{sec:case-carevoice} introduces the primary case, CareVoiceOS Next. Section \ref{sec:case-requirements} sets the product against the ten requirements, and Section \ref{sec:case-workflows} follows typical requests through it. Section \ref{sec:case-observations} records what building it showed. Sections \ref{sec:case-banking} and \ref{sec:case-health} sketch retail banking and healthcare, and Section \ref{sec:case-carryover} summarises what carries over and what has to change.
:::

## The primary case: CareVoiceOS Next {#sec:case-carevoice}

**[YOU WRITE]**

::: guide
**Draft**

CareVoiceOS Next is a platform from The CareVoice Limited that an insurer embeds in its own customer app. It provides health and wellbeing services, a navigation component that guides a customer to the service or action that suits them, and a conversational concierge offered as one of those services. Each insurer runs its own deployment, so its customers' data stays within its own environment. **[CONFIRM]** PATH is the company's earlier product for guiding customers along health pathways, and the navigation component of CareVoiceOS Next grew out of it.

The concierge is the part this thesis is concerned with. It answers customers' questions about their plan and about everyday wellbeing, points them to the services in the app, and hands over to a person when that is the right outcome.

*Relationship to this thesis.* The architecture of Chapter \ref{sec:architecture} was developed alongside the concierge, and the thesis is written as its reference design. Parts of the design run in the product today and parts are on its roadmap; Section \ref{sec:arch-case} lists which. Where this chapter describes behaviour, it says whether that behaviour is built or intended.

*The two contexts in the product.* The division of Section \ref{sec:problem-setting} maps directly onto the product. The conversation with the concierge is kept on the customer's device, and that is the customer edge context. The services a customer uses generate their own data, each under a declared data class with its own consent and retention rules, and a data officer approves which of it may be used by AI. That is the customer services context. The two were governed separately in the product before this thesis gave them names.
:::

## The product against the requirements {#sec:case-requirements}

**[YOU WRITE]**

::: guide
**Draft**

Table 9.1 sets the product, as of December 2026, against the requirements of Section \ref{sec:problem-requirements}.

| Req. | In the product today | Still to come |
|---|---|---|
| R1 Edge context not kept on the backend | Conversation is stored on the device only; the session context is sealed and carried by the device | — |
| R2 See and erase | *New chat* clears the conversation; destroying the customer's key makes sealed contexts unreadable | Long-term memory and its memory view |
| R3 Redaction before data leaves the device | Rules with check digits run on the server before any model call | Redaction on the device, the token vault and the model layer |
| R4 Useful, context-aware answers | Recent turns and a running summary; a short services context note | Long-term memory items |
| R5 Checks in proportion to risk | Safety rules before the model; answers only from approved knowledge; deterministic checks; hand-over to a person | Risk tiers, the per-turn judge and per-tier thresholds |
| R6 Traceable without the conversation | Turn records without text; a chained log of governance decisions | Verifying a customer's copy against a turn record |
| R7 Runs on ordinary devices | Not yet applicable: no model runs on the device | To be measured (Experiments A and D) |
| R8 No runtime per customer | One shared, stateless backend per insurer | — |
| R9 Tool use within the boundary | Cards that open prebuilt journeys; brokered calls that show the model only declared fields; figures as slots | The action handler on the device |
| R10 Services context under governance | Built from approved service data only; rebuilt on change; forgotten on erasure | — |

The pattern in the table is consistent. What concerns the backend, and what it must not keep, is largely built. What moves work onto the device, and what grades answers by risk, is the roadmap. That is also the order of dependency: device redaction and risk tiers are the subjects of the experiments in Chapter \ref{sec:experiments}, and the product waits on their results.
:::

## Typical requests {#sec:case-workflows}

**[YOU WRITE]**

::: guide
**Draft**

Table 9.2 shows how five typical requests are handled under the design.

| Request | Tier | How it is handled | What the model sees |
|---|---|---|---|
| "What is a deductible?" | 1 | Answered from approved knowledge | Approved passages |
| "Show me my policy" | 2 | A card opens the policy screen | Nothing about the policy |
| "How do I start a claim?" | 2 | A short explanation and a card into the claims journey | Approved passages |
| "How much physiotherapy do I have left?" | 3 | The limit is filled in as a slot; the balance is shown by a system action | A label for the limit; nothing about the balance |
| "I've had an accident and need to claim" | 3 | Safety rules run first; then the claims journey, and a person where the insurer requires it | The request, tokenised |

Three of these show the design at work.

*A general question.* "What is a deductible?" is the same for every customer. The concierge searches the insurer's approved knowledge, writes a short answer in the customer's language, and cites the article it used. If the insurer has published nothing on the subject, the concierge says it cannot help with that and offers the contact route. It does not answer from the model's general knowledge. This is built.

*A request to see something.* "Show me my policy" does not need a generated answer at all. The concierge replies with a card that opens the policy screen in the app. The policy details go from the insurer's system to the customer's screen, and never to the model. In the product today the card opens a prebuilt journey; resolving a policy number the customer typed, on the device, belongs to the roadmap.

*A question about the customer's own entitlement.* "How much physiotherapy do I have left?" combines a figure that is the same for everyone on the plan, the annual limit, with one that is the customer's own, the balance. The limit is held as an approved fact and filled into the answer as a slot, so the model writes the sentence without seeing the number. The balance is the customer's data and a Tier 3 value: under the design it is shown by a system action. Until the insurer's claims system is connected, the product declines the balance and offers the contact route, which is the design's fallback working as intended.
:::

## What building it showed {#sec:case-observations}

**[YOU WRITE]**

::: guide
**Draft** (these are observations for the author to confirm, change or replace)

*Slots removed the hardest objection first.* The first question an insurer asks of a generative assistant is whether it can state a wrong amount. Taking figures out of the model's hands answered that question before any discussion of thresholds, and made the rest of the conversation about risk possible.

*The sealed context made a stateless backend practical.* Keeping no conversation on the server could have meant an assistant with no memory. Letting the device carry a sealed context kept the conversation coherent without a conversation store, and without trusting the device with what the model would be told.

*Server-side redaction came first, and that order is defensible.* The rules, their check digits and the operator tools to manage them were built on the server, where they are easiest to test. They are the same rules the device will run. The cost is stated in Section \ref{sec:arch-case}: until the device layer exists, the customer's text reaches the backend as written.

*Approving content once scaled better than reviewing answers.* Having a competent person approve clinical and financial articles before use put human judgement where it could keep pace. Nothing comparable is possible per turn.

*Declining is a feature.* Early testers read a decline as a failure. In a regulated service, an assistant that says it cannot help and offers a person is behaving correctly, and how often it does so is a measure the insurer wants to see.
:::

## Retail banking {#sec:case-banking}

**[YOU WRITE]**

::: guide
**Draft**

This section and the next are sketches. They reason from the design and have not been implemented.

A bank's assistant handles requests much like an insurer's: general questions about products, requests to see an account, and requests that touch money. In Hong Kong the HKMA's expectations for generative AI in customer-facing use apply directly [@hkma-genai2024], and where the assistant touches investment products, so does the SFC's treatment of recommendations and advice as a high-risk use [@sfc-genai2024].

*What stays the same.* The identifiers are, if anything, better suited to the rule layer: card numbers and account numbers have fixed formats and check digits. Balances and transactions are the customer's own values, so they are shown by system action and never generated. Fees and rates are approved facts filled in as slots. The two contexts apply unchanged, with the bank's core systems as the services context.

*What changes.* Two things. First, more requests are Tier 3. A balance, a transfer, a disputed transaction: most of what a customer wants from a bank involves their own money, so the share of turns answered generatively will be lower than in insurance, and the assistant's value lies more in routing well than in explaining. Second, a payment is an action with immediate effect. The design's rule that the model proposes and does not execute matters more here: a transfer is completed in the bank's own authenticated journey, with its existing confirmation steps, and the assistant's part ends at opening it.

*Where it strains.* Investment questions. The line between explaining a product and recommending it is the line the SFC draws, and a customer does not always phrase their question on one side of it. The tier rule of Section \ref{sec:og-assign} places anything uncertain in Tier 3, which is the safe default, but a bank would need to test that boundary carefully.
:::

## Healthcare {#sec:case-health}

**[YOU WRITE]**

::: guide
**Draft**

A hospital or clinic assistant books appointments, answers questions about services, and is asked about symptoms. Health information is the most protected class of data in every regime reviewed in Section \ref{sec:bg-regulation}; the HIPAA rule that only the minimum necessary information is used is the clearest statement of the principle [@hipaa-privacy].

*What stays the same.* Keeping the conversation on the patient's device suits this setting well, because the conversation is the sensitive record. Appointment booking is Tier 2 and is handled as a system action into the booking journey. Safety rules that run before any model call, and hand-over to a person, are already central to the design.

*What changes.* The split between identifiers and content, on which Chapter \ref{sec:pii} relies, protects less. In insurance, removing the policy number and the name leaves a question about physiotherapy cover that says little about anyone. In healthcare, what remains after the identifiers are removed is the symptom itself, which is the sensitive part. Redaction still limits who can be linked to it, but the content the model must see is health data. The other controls carry more weight as a result: a bounded context that expires, nothing conversational kept on the backend, and no retention at the inference service. Long-term memory would stay off unless the patient chose otherwise.

*Where it strains.* Symptom questions. An assistant must not diagnose, and "what could this be?" is a request for exactly that. The design's answer is its scope criterion and its fallbacks: general information from approved clinical content, and a route to a clinician for anything specific to the patient. Whether that is useful enough to justify the assistant is a question for clinicians, not for this thesis. A patient in distress is the case that matters most, and the rules that catch it must be the organisation's own, approved by its clinical lead.
:::

## What carries over {#sec:case-carryover}

**[YOU WRITE]**

::: guide
**Draft**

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

The parts of the design that concern where data lives and what is recorded carry over without change. What differs between sectors is the mix of tiers and how much the identifier and content split achieves. Both affect how much of the assistant's work can be generative, and neither changes the architecture.

The weaker points these sketches expose are accepted as such. The design is a proposition for how a governed chat assistant can be built in a regulated sector, tested on one case. It does not claim to be ready for every market, and the sketches show where it holds and where further work would be needed before it could be.
:::
