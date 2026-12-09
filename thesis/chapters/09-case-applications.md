# Case Applications {#sec:cases}

**[YOU WRITE]**

::: guide
**Purpose of this chapter.** Show the architecture in a real setting, and test how far it carries over to other regulated sectors (objective v in Section \ref{sec:intro-objectives}).
:::

## CareVoice: CareVoiceOS Next and PATH (primary case) {#sec:case-carevoice}

**[YOU WRITE]**

::: guide
- Introduce The CareVoice Limited and the two products this thesis draws on: **CareVoiceOS Next** and **PATH**. Say in your own words what each one is and which part of the architecture it covers.
- Say clearly what is built and running, what is built but not yet in use, and what is proposed in this thesis only.
- State the relationship plainly: this thesis is the reference design and CareVoiceOS Next is its first implementation; the status table is in Section \ref{sec:arch-case}.
- Explain the product's two layers of data in the thesis's terms: the customer edge context, and the customer services context that its services already generate and govern (data classes, consent, approvals).
- Map requirements R1–R10 to how the products meet them (a table works well).
- Walk through workflows, one per tier and tool pattern:

| Workflow | Tier | Pattern |
|---|---|---|
| Policy Q&A ("what is a deductible?") | 1 | Model answer from approved knowledge |
| Show my policy details | 2 | Device-side system action |
| Start a claim / route to the right journey | 2 | System action or prebuilt journey |
| "How much physiotherapy is left?" | 3 | Model-executed tool with reduced result, or system action |
| First notice of loss, payment | 3 | Prebuilt journey and human review |

- **Public repository:** the company and products may be named (permission given). Still no customer or client data, internal identifiers, credentials, internal URLs or unreleased plans. Run `make lint` before every push.
:::

## Other regulated settings (comparative sketches) {#sec:case-others}

**[YOU WRITE]**

::: guide
Comparative sketches, not full implementations. For each: what changes in the regulation, the data and the risk tiers, and whether the architecture still holds.

- *Retail banking (Hong Kong):* account enquiry, transaction dispute; HKMA GenAI circular [@hkma-genai2024]; financial identifiers (account numbers, card numbers); payments as Tier 3.
- *Hospital or clinic:* appointment booking, symptom questions; health data as the most sensitive class; HIPAA minimum necessary [@hipaa-privacy] as the comparison; where the design must hand over to a clinician.
:::
