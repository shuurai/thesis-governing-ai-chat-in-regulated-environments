# PII Governance at the Inference Boundary {#sec:pii}

**[YOU WRITE]**

::: guide
**AI-assisted draft (2026-12-09), written from the author's Chapters 1–4. Rewrite each section in your own words, then delete these blocks.**

Three things to check as you rewrite:

1. *Model facts.* The figures in Table 5.2 come from each model's own published card, read in December 2026. They are the publishers' claims, not measurements. Re-check them before submission, and replace them with your own numbers once Experiment A has run.
2. *Languages.* By the author's decision the thesis evaluates English and the languages each chosen model supports natively. Chinese is tested only if a chosen model supports it. Training a model for a specific language is out of scope and is recorded as a follow-on requirement.
3. *Status.* The product today runs the server-side pass only (Section \ref{sec:arch-case}). The device layer in this chapter is design.

**Draft: chapter opening**

This chapter sets out how the architecture keeps personal, health and financial data within its boundary. It addresses the design side of RQ2 and requirements R3 and R9. Section \ref{sec:pii-why-edge} argues why redaction belongs on the device. Section \ref{sec:pii-entities} defines what is treated as sensitive, and what is deliberately left alone. Section \ref{sec:pii-pipeline} describes the detection pipeline, and Section \ref{sec:pii-tokenisation} the way detected values are replaced and restored. Section \ref{sec:pii-second-pass} covers the second pass on the server. Section \ref{sec:pii-tools} extends the boundary to tool calls and to the customer services context. Section \ref{sec:pii-limits} states what the design does not achieve. The claims made here are tested in Experiments A and E (Sections \ref{sec:exp-a} and \ref{sec:exp-e}).
:::

## Why redaction happens on the device {#sec:pii-why-edge}

**[YOU WRITE]**

::: guide
**Draft**

Most redaction today runs on the server: the customer's message arrives as written, and a service masks it before it is passed to a model. This protects the model's input, but by then the text has already crossed the egress boundary. It has passed through a network, a gateway, and whatever logs, traces and error reports sit along the way. Each of these is a place where personal data can be retained by accident, and each has to be covered by the organisation's retention and erasure processes.

Three arguments place the first layer of redaction on the device instead.

*Minimisation.* The regimes reviewed in Section \ref{sec:bg-regulation} ask that no more personal data is processed than the purpose needs. If the assistant can answer "is physiotherapy covered under my policy?" without the backend ever holding the policy number, then the backend does not need it, and should not receive it.

*The trust assumption.* Section \ref{sec:problem-scope} treats the backend and the inference service as honest but curious: anything they receive may be logged or kept. The only way to be sure a value is not kept is not to send it.

*Erasure.* What never left the device does not have to be found and deleted later. The token vault is cleared with the chat, and nothing on the backend can be linked back to the value.

The server-side pass is kept, with a different role. On the device, redaction is the control. On the server, it is the check on that control: it catches what the device missed, and it measures how often that happens (Section \ref{sec:pii-second-pass}).
:::

## What is treated as sensitive {#sec:pii-entities}

**[YOU WRITE]**

::: guide
**Draft**

Not everything personal can be removed without destroying the question. "Is physiotherapy covered?" contains health information, and an assistant that could not see the word *physiotherapy* could not answer. The design therefore separates **identifiers**, which say *who* the customer is, from **content**, which says *what* they are asking about. Identifiers are removed. Content is kept, because once the identifiers are gone it is far harder to link to a person, and because the answer depends on it.

Table 5.1 lists the classes and how each is treated.

| Class | Examples | Detected by | Treatment |
|---|---|---|---|
| Structured identifiers | Card numbers, bank account numbers and IBANs, HKID and other national identity numbers, passport numbers, policy and claim numbers, phone numbers, email addresses | Rules with check digits | Tokenised |
| Unstructured identifiers | Names of the customer and of other people, street addresses, employers, usernames | NER model | Tokenised |
| Quasi-identifiers | Full date of birth, exact postcode, vehicle registration | Rules | Tokenised |
| Context the answer needs | Age, a bare date, an amount, a condition or treatment, a city | Not detected as identifiers | Left in place |
| Secrets | Passwords, one-time codes, card security codes | Rules | Blocked: removed and not restorable; the customer is told not to share them |

Two choices here deserve a defence. First, leaving conditions and treatments in place is a deliberate trade against T2: removing them would protect little once identifiers are gone and would cost most of the assistant's usefulness. Section \ref{sec:pii-limits} returns to the residual risk. Second, the operating point is biased towards recall. A missed identifier leaks; an over-redacted word costs some understanding. Where the two conflict, the design accepts the second.

The customer also types other people's data: a spouse's name, a child's date of birth, a doctor's address. These are tokenised in the same way. Those people have not agreed to anything, which makes minimising their data more important, not less.
:::

## Hybrid detection pipeline {#sec:pii-pipeline}

**[YOU WRITE]** **[DATA / SOURCE NEEDED]**

::: guide
**Draft**

Detection runs in four steps on the device, in a few tens of milliseconds, before the message is sent.

**Step 0: normalise.** People do not type identifiers cleanly, and text can carry characters that look the same and are not. Before any detection, the text is put into a standard form: Unicode compatibility normalisation [@unicode-uax15], full-width digits and letters folded to half-width, zero-width and direction-control characters removed, and look-alike digits and symbols mapped to their common form [@unicode-uts39]. Without this step, a card number typed in full-width digits, or broken up by invisible characters, passes every rule that follows. Detection runs on the normalised text; the positions are mapped back to the original.

**Step 1: rules with check digits.** Structured identifiers have a known shape, and most carry a check digit: the Luhn check for card numbers, mod-97 for IBANs, and national schemes such as the check character of the Hong Kong identity card. A rule matches the shape and then verifies the check digit. The check digit is what makes this layer precise: a random run of digits that happens to fit the pattern is rejected, so few harmless numbers are removed by mistake. Rules are also *explainable*. For any redaction, the system can say which rule fired and why, and a compliance officer can read the rule set. Rules are grouped by market and language, and the organisation can switch them on or off and add its own, such as the format of its policy numbers. Supporting a new market or language at this layer means adding rules, not changing the design. Each rule ships with an example that must match and a counter-example that must not, checked automatically.

**Step 2: a small NER model.** No pattern describes a name or an address. For these, a compact token-classification model runs on the device. The constraints are those of a phone app: the model must be small enough not to burden the download, fast enough to run on every message, and must work offline. The success criteria for H4 set a budget of 25 MB and 150 ms at p95 for all on-device stages together (Section \ref{sec:rq-criteria}).

Table 5.2 lists candidate models that publish a version small enough for a device. The figures are as stated on each model's card in December 2026 and have not been verified by the author.

| Model | Size of the on-device version | Languages stated | Licence | Notes |
|---|---|---|---|---|
| newmean-pii-small [@newmean-pii] | About 7 MB (4-bit ONNX) | 54 | Apache-2.0 | Runs in WebAssembly; larger and smaller tiers exist |
| Rampart [@rampart] | 14.7 MB (4-bit ONNX) | 7, Latin script | CC BY 4.0 | Ships with its own rule layer; its tokenizer is built for Latin script |
| Desert Ant Labs Redact [@desertant-redact] | About 12 MB | 27, European | Source-available; free below a usage threshold | Core ML, LiteRT and WebAssembly builds |
| OpenMed PII, small clinical variants [@openmed] | From about 33 million parameters | English clinical text first | Apache-2.0 | Aimed at clinical identifiers; heavier |

Larger models, including GLiNER-based PII models [@zaratiana2024gliner] and server-side toolkits such as Presidio [@presidio], are too heavy for a phone. They are used in this thesis as reference points in offline evaluation, and are candidates for the server-side pass.

*Languages.* The two layers scale to new languages differently. Rules are extended by adding rules: a new market's identity number, phone format or address pattern is a new entry in the rule set, with its check digit where one exists. The model is different. A small model covers the languages it was trained on and little else, and two of the four candidates are built for European languages only.

This thesis therefore evaluates the pipeline in English, and in the other languages each chosen model supports natively according to its card. Where a chosen model states support for Chinese, Chinese is tested and reported separately. Training or fine-tuning a model for a particular language is outside the scope of this thesis. The purpose here is to establish whether the hybrid approach works within the limits of a device (H2, H4). If it does, a model that covers the languages of a given market, for Hong Kong Traditional Chinese and mixed Chinese–English text, becomes a requirement for deployment there, and is recorded as such in Chapter \ref{sec:future}. Such a model would be trained on synthetic sentences and on text the organisation has approved as de-identified. It cannot be trained on customer conversations, because none are kept.

**Step 3: merge.** Rules and model may both mark the same text, or overlapping parts of it. The spans are merged: where they overlap, the union is taken, and a rule's label is preferred over the model's because it is the more certain. The result is one list of spans with a type for each.

The two layers are kept separate on purpose. The rules give certainty and an explanation for the identifiers that matter most in a regulated business. The model gives coverage for what rules cannot describe. Either alone fails H2's test: rules miss names and addresses, and a small model alone is less reliable on numbers than a check digit.
:::

## Tokenisation and restoration {#sec:pii-tokenisation}

**[YOU WRITE]**

::: guide
**Draft**

*Typed surrogates.* Each detected value is replaced by a surrogate that states its type and an index: `[PERSON_1]`, `[POLICY_1]`, `[PHONE_2]`. The type lets the model keep reasoning ("the policy the customer mentioned"), and the index lets it tell two people or two policies apart. The format is fixed, so that prompts, checks and evaluation cases do not change when a detection layer is improved.

*Why not realistic fake values.* An alternative is to replace each value with a plausible invented one. The design rejects this for an assistant that acts on what it reads. A fake policy number looks real to the model and to every downstream check, can collide with a real one, and makes it impossible to tell from a log whether a value was redacted. A bracketed surrogate cannot be mistaken for data.

*The vault.* The mapping from surrogate to value is held in a vault in the app's protected storage. The same value receives the same surrogate for the life of the chat, so the model can follow a person or a policy across turns. This gives most of the benefit of resolving references across turns without any further model. The vault is cleared when the chat ends: on *New chat*, on expiry, on sign-out and on erasure. It is never sent.

*On the way back.* The model is instructed to repeat surrogates exactly and never to invent one. The reply is checked on the server: a surrogate that was not issued in this chat, or a value that looks like an identifier, blocks the answer. The device then restores the surrogates from the vault, so that the customer reads their own policy number, which the model never saw.

*What the backend holds.* Because the message is tokenised before it leaves, everything derived from it on the server side is tokenised too: the sealed session context, the model's input, any trace. The audit record holds a keyed hash of the tokenised question (Chapter \ref{sec:audit}).

*What this is in law.* Tokenisation is pseudonymisation. Under the GDPR, pseudonymised data remains personal data [@gdpr2016, Recital 26], and the design does not claim otherwise. What changes is who can reverse it: only the customer's device. For the backend and the inference service, re-identification would require information they do not have.
:::

## The second pass on the server {#sec:pii-second-pass}

**[YOU WRITE]**

::: guide
**Draft**

The API gateway runs the same normalisation and rules, and where it is deployed the same or a larger model, on every message it receives. Three things follow.

*It masks what the device missed.* Anything found is tokenised before the message goes further. These server-issued surrogates cannot be restored on the device, so the customer may see a bracketed token in the reply. That is the correct failure: a visible gap is better than a leak.

*It counts.* Under this design a detection on the server is a **leak**: evidence that the first layer failed. Leaks are counted by entity type, without storing the value. The leak rate becomes an operational measure of the device layer in real use, which no offline test can give, and a rising rate blocks a release.

*It covers what the device cannot.* The second pass also applies to text that does not come from the customer's keyboard: tool results, and the customer services context (Section \ref{sec:pii-tools}). And it protects customers on an old app version, or a device too limited to run the model.

The second pass never logs the text it inspects.
:::

## Tool arguments, tool results and the services context {#sec:pii-tools}

**[YOU WRITE]**

::: guide
**Draft**

Redacting what the customer types closes one path across the boundary. T5 identified a second: the tools the assistant can use (Section \ref{sec:problem-dilemma}). A third is the customer services context (P8). Table 5.3 sets out how the boundary is held on each.

| Route | Identifier going out | Data coming back | What the model sees |
|---|---|---|---|
| System action on the device | The device resolves the surrogate from its vault and calls the business API as the customer | Shown in a prebuilt screen | Nothing |
| Model-executed tool | The tool gateway obtains the real argument through an authenticated channel that does not pass through the model | Reduced to the fields declared for that tool; exact values as slots | Declared fields only |
| Customer services context | None: built ahead of time for the signed-in customer | A short note from items approved for AI use | The note, minimised |

*Arguments.* The model only ever holds `[POLICY_1]`. In a system action that is enough: the model proposes the action with the surrogate, and the device, which holds the vault, completes it. For a model-executed tool, the backend needs the real value. It must not get it by having the device reveal the vault. Instead, the argument is taken from what the backend is already entitled to know: the signed-in customer's own records. "My policy" resolves to the customer's policies through their authenticated session, not through the number they typed. Where the customer has more than one, the assistant asks which, by a label that is not an identifier. A typed identifier that does not belong to the signed-in customer is never resolved.

*Results.* Every tool declares which of its fields the model may see. The tool gateway passes those and drops the rest, so a policy lookup can return the benefit name and its limit without the policyholder's name, address or beneficiaries. Fields that must be exact are passed as slots and filled in after the checks (P6). What remains goes through the second pass like any other text.

*The services context.* The note is built from service data that has been approved for AI use, under each service's data class and the customer's consent (R10). It is written to carry no identifiers and no exact values. It is still passed through the second pass before it reaches the model, because a preference or an interest recorded as free text can contain anything.

*Choosing the route.* Section \ref{sec:arch-flow} gave the rule: data that only needs to be shown goes by system action; data the model must reason over goes by a model-executed tool, under the stricter checks of its tier. Experiment E measures what each route costs in task success and what it saves in exposure.
:::

## Limitations and defence in depth {#sec:pii-limits}

**[YOU WRITE]** **[DATA / SOURCE NEEDED]**

::: guide
**Draft**

No single layer is trusted to be complete. Table 5.4 lists the layers in the order data meets them.

| Layer | Where | Catches |
|---|---|---|
| 1. Normalisation, rules and model | Device | Identifiers in what the customer types |
| 2. Second pass with leak count | API gateway | What layer 1 missed; text from tools and the services context |
| 3. Declared fields and slots | Tool gateway | Business data the model does not need |
| 4. Output check | Evaluators | Identifiers or unissued surrogates in the reply |
| 5. Masked, short-lived traces; audit by hash | Observability and audit | Retention of whatever still got through |

The design has limits that these layers do not remove.

*Detection is imperfect.* A small model will miss some names and addresses, and it cannot be relied on in languages and scripts it was not trained on. In such a language only the rule layer and the second pass protect the customer, until a model for that language is added. H2 sets a bar, not a guarantee.

*Removing identifiers is not anonymisation.* A person can be identified from a combination of details none of which is an identifier: a rare condition, a small employer, a district [@lison2021anonymisation]. The design keeps such content because the answer needs it. The mitigations are that the model's context is bounded and expires (P1), that nothing conversational is kept on the backend, and that the inference service is asked to retain nothing. The risk is reduced, not eliminated, and the thesis does not describe redacted conversation as anonymous.

*Free text in tool results.* Field allow-lists work for structured data. A free-text field, such as a claim note, may hold identifiers no declaration anticipates. Such fields should not be declared visible to the model; where they must be, they depend on the second pass.

*Photos and files.* The scope of this thesis includes images only as text descriptions (Section \ref{sec:intro-objectives}). A photograph of a document can carry every identifier in this chapter, and redacting it on the device is left to future work (Chapter \ref{sec:future}).

*The device.* The design assumes a device that is not compromised (Section \ref{sec:problem-scope}). The vault and the chat store rely on the operating system's protection, and operating-system backups must be prevented from copying them elsewhere (Chapter \ref{sec:memory}).

*Cost on the device.* The model adds to the size of the app and to the time before a message is sent. Experiments A and D report both.
:::
