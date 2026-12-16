# PII Governance at the Inference Boundary {#sec:pii}

This chapter sets out how the proposed architecture keeps personal, health, financial and other regulated data within its boundary, which is the design side of RQ2 and of requirements R3 and R9. It first argues why redaction belongs on the device (Section \ref{sec:pii-why-edge}), then defines what is treated as sensitive and what is deliberately left alone (Section \ref{sec:pii-entities}). The detection pipeline is described next (Section \ref{sec:pii-pipeline}), followed by how detected values are replaced and restored (Section \ref{sec:pii-tokenisation}) and the second pass on the server (Section \ref{sec:pii-second-pass}). Section \ref{sec:pii-tools} extends the boundary to tool calls and to the customer services context, and Section \ref{sec:pii-limits} states what the design does not achieve. The claims made here are tested in Experiments A and E (Sections \ref{sec:exp-a} and \ref{sec:exp-e}).

## Why redaction happens on the device {#sec:pii-why-edge}

Most redaction today runs on the server, where the customer's message arrives as written and a service or processor masks it before it is passed to a model or to storage. This protects the model's input, however by then the text has already crossed the egress boundary, and passed through a network, a gateway, and whatever logs, traces and error reports sit along the way. Any of these can keep personal data by accident, therefore all of them have to be covered by the organization's retention and erasure processes.

There are three reasons for placing the first layer of redaction on the device instead.

*Minimization.* The regimes reviewed in Section \ref{sec:bg-regulation} ask that no more personal data is processed than the purpose needs. If the assistant can answer "is physiotherapy covered under my policy?" without the backend ever holding the policy number, then the backend does not need it, and should not receive it. The architecture designed by this thesis assumes no prior knowledge of any external systems that go beyond the egress boundary. Therefore, if a backend component such as a service, an edge function (not edge device) or any other similar processor from an insurer's internal stack already holds, or is able to access, a piece of information such as a user's policy number, then that is assumed to be a privilege approved for that service.

*The trust assumption.* Section \ref{sec:problem-scope} treats the backend and the inference service as honest but curious, i.e. anything they receive may be logged or kept. So if a value must not be kept, the only certain way is to not send it at all.

*Erasure.* Data that never left the device does not need to be found and deleted later on. The token vault is cleared with the chat, and nothing on the backend can be linked back to the value.

The server-side pass is still kept, however with a different role. The redaction on the device is the actual control, while the pass on the server checks that control, by catching what the device missed and measuring how often that happens (Section \ref{sec:pii-second-pass}).

## What is treated as sensitive {#sec:pii-entities}

Not everything personal can be removed without destroying the intention of the question. "Is my chemotherapy covered?" contains suggestive health information about the user, and an assistant that could not see the word *chemotherapy* would not be able to answer the question with any useful information. The design therefore separates **identifiers**, which say *who* the customer is, from **content**, which says *what* they are asking about. Identifiers are removed, while content is kept, as once the identifiers are gone it is far harder to link the content to a person.

Table \ref{tbl:pii-classes} lists the classes and how each is treated.

| Class | Examples | Detected by | Treatment |
|---|---|---|---|
| Structured identifiers | Card numbers, bank account numbers and IBANs, HKID and other national identity numbers, passport numbers, policy and claim numbers, phone numbers, email addresses | Rules with check digits | Tokenized |
| Unstructured identifiers | Names of the customer and of other people, street addresses, employers, usernames | NER model | Tokenized |
| Quasi-identifiers | Full date of birth, exact postcode, vehicle registration | Rules | Tokenized |
| Context the answer needs | Age, a bare date, an amount, a condition or treatment, a city | Not detected as identifiers | Left in place |
| Secrets | Passwords, one-time codes, card security codes | Rules | Blocked: removed and not restorable; the customer is told not to share them |

Table: Classes of sensitive data and how each is treated \label{tbl:pii-classes}

Two of these choices need explaining. Leaving conditions and treatments in place is a deliberate trade-off against T2, as removing them would protect little once the identifiers are gone, but would cost most of the assistant's usefulness (Section \ref{sec:pii-limits} returns to the residual risk). Also, the operating point is biased towards recall. A missed identifier is a leak, while an over-redacted word costs some or all of the semantic and contextual understanding, and where the two conflict, the design accepts the second.

The customer may also include other people's data in a message, e.g. a spouse's name, a child's date of birth or a doctor's address. These are tokenized in the same way, and obviously minimizing them matters even more, as those people have not agreed to anything.

## Hybrid detection pipeline {#sec:pii-pipeline}

Detection runs in four steps on the device, before the message is sent, in roughly 10 to 100 milliseconds (Experiment D measured up to 102 ms at p95 on a phone). Obviously, depending on the length of text and the NER models used, the speed may vary.

**Step 0: normalize.** People do not type identifiers cleanly, and text can carry characters that look the same and are not. Before any detection, the text is put into a standard form: Unicode compatibility normalization [@unicode-uax15], full-width digits and letters folded to half-width, zero-width and direction-control characters removed, and look-alike digits and symbols mapped to their common form [@unicode-uts39]. Without this step, a card number typed in full-width digits, or broken up by invisible characters, would pass every rule that follows. Detection then runs on the normalized text, and the positions are mapped back to the original.

**Step 1: rules with check digits.** Structured identifiers have a known shape, and most carry a check digit: the Luhn check for card numbers, mod-97 for IBANs, and national schemes such as the check character of the Hong Kong identity card. A rule matches the shape and then verifies the check digit. The check digit is what makes this layer precise, as a random run of digits that happens to fit the pattern is rejected, so very few harmless numbers are removed by mistake. The same check is also its weakness, because an identifier mistyped by a single character fails its check digit and is let through. Experiment A's follow-up showed that the rules alone miss most identifiers with one typing error, and that they are case-sensitive, which leaves those cases to the model (Section \ref{sec:exp-a}). Rules are also *explainable*. For any redaction, the system can say which rule fired and why, and a compliance officer can read the rule set. Rules are grouped by market and language, and the organization can switch them on or off and add its own, such as the format of its policy numbers. Supporting a new market or language at this layer only means adding rules, and the design stays the same. Each rule ships with an example that must match and a counter-example that must not, checked automatically. It is recommended for rules to be configurable, and preloaded or live loaded into the device, as rules may need to adapt over time to accommodate new shapes.

**Step 2: a small NER model.** No pattern describes a name or an address. For these, a compact token-classification model runs on the device. The constraints are those of a phone app: the model must be small enough not to burden the download, fast enough to run on every message, and must work offline. The success criteria for H4 set a budget of 25 MB and 150 ms at p95 for all on-device stages together (Section \ref{sec:rq-criteria}). If not pre-built into the app package, it could be provided as a downloadable package within the app to reduce initial file size, and enable extensibility. The small downside is that the user has to go through an in-app model download journey, with specific consents and agreements to acknowledge.

Table \ref{tbl:pii-models} lists candidate models that publish a version small enough for a device. The figures are as stated on each model's card in December 2026 with stats partly verified through the experiments of the thesis.

| Model | Size of the on-device version | Languages stated | License | Notes |
|---|---|---|---|---|
| newmean-pii-small [@newmean-pii] | About 7 MB (4-bit ONNX) | 54 | Apache-2.0 | Runs in WebAssembly; larger and smaller tiers exist |
| Rampart [@rampart] | 14.7 MB (4-bit ONNX) | 7, Latin script | CC BY 4.0 | Ships with its own rule layer; its tokenizer is built for Latin script |
| Desert Ant Labs Redact [@desertant-redact] | About 25 MB | 27 (EU languages, Norwegian and Icelandic) | Source-available; free for most apps, commercial license at scale | Core ML, WebAssembly and Node builds; just above the 25 MB budget of H4 |
| OpenMed PII, small clinical variants [@openmed] | From about 33 million parameters | Clinical text; PII support for 42 language codes | SDK under Apache-2.0; model terms vary | Aimed at clinical identifiers; heavier |

Table: Candidate NER models with a version small enough for a device \label{tbl:pii-models}

Larger models, including GLiNER-based PII models [@zaratiana2024gliner] and server-side toolkits such as Presidio [@presidio], are too heavy for a phone. They were not used in the experiments of this thesis, however they are candidates for the server-side pass.

*Languages.* As stated in Section \ref{sec:problem-scope}, language support is out of scope and the experiments are run in English. For the redaction pipeline specifically, another language means new rules for its identifiers and a model that covers it. Such a model would be trained on synthetic sentences and on text approved as de-identified, and never on customer conversations, because none are kept.

**Step 3: merge.** Rules and model may both mark the same text, or overlapping parts of it. The spans are merged: where they overlap, the union is taken, and a rule's label is preferred over the model's because it is the more certain. The result is one list of spans with a type for each.

The two layers are kept separate on purpose. The rules give certainty and an explanation for the identifiers that matter most in a regulated business, while the model gives coverage for what rules cannot describe. Neither of them is enough alone for H2's test, as the rules miss names and addresses, and a small model alone is less reliable on numbers than a check digit (Experiment A confirmed both).

## Tokenization and restoration {#sec:pii-tokenisation}

*Typed surrogates.* Each detected value is replaced by a surrogate that states its type and an index: `[PERSON_1]`, `[POLICY_1]`, `[PHONE_2]`. With the type, the model can still reason about it ("the policy the customer mentioned"), and with the index it can tell two people or two policies apart. The format is fixed, so that prompts, checks and evaluation cases do not change when a detection layer is improved.

*Why not realistic fake values.* An alternative is to replace each value with a plausible invented one. The design rejects this for an assistant that acts on what it reads. A fake policy number looks real to the model and to every downstream check, and it can even collide with a real one. It also makes it impossible to tell from a log whether a value was redacted or not, which is never a problem with a bracketed surrogate.

*The vault.* The mapping from surrogate to value is held in a vault in the app's protected storage. The same value receives the same surrogate for the life of the chat, so the model can follow a person or a policy across turns. This gives most of the benefit of resolving references across turns without any further model. The vault is cleared when the chat ends (on *New chat*, expiry, sign-out or erasure), and it is never sent anywhere.

*On the way back.* The model is instructed to repeat surrogates exactly and never to invent one. The reply is checked on the server: a surrogate that was not issued in this chat, or a value that looks like an identifier, blocks the answer. The device then restores the surrogates from the vault, so that the customer reads their own policy number, which the model never saw.

*What the backend holds.* Because the message is tokenized before it leaves, everything derived from it on the server side is tokenized too: the sealed session context, the model's input, any trace. The design calls for the audit record to hold a keyed hash of the tokenized question (Chapter \ref{sec:audit}). The case product currently uses a hash without a key, which the non-retention test showed can be used to confirm a guessed message (Section \ref{sec:exp-b}).

*What this is in law.* In legal terms, tokenization is pseudonymization, and under the GDPR pseudonymized data remains personal data [@gdpr2016, Recital 26], which the design does not dispute. The difference is that only the customer's device can reverse it, as the backend and the inference service do not have the information needed to re-identify the customer.


## The second pass on the server {#sec:pii-second-pass}

The API gateway runs the same normalization and rules on every message it receives, together with the same model, or a larger one configured for this purpose, where it is deployed. This second pass does three things.

*It masks what the device missed.* Anything found is tokenized before the message goes further. These server-issued surrogates cannot be restored on the device, so the customer may see a bracketed token in the reply, which is acceptable as a visible gap is still better than a leak.

*It counts.* Each detection on the server is counted as a leak (P2) by entity type, without storing the value. The leak rate therefore becomes an operational measure of how the device layer performs in real use, which no offline test can give, and a rising rate should block a release.

*It covers what the device cannot.* The second pass also applies to text that does not come from the customer's keyboard: tool results, and the customer services context (Section \ref{sec:pii-tools}). It also protects customers who are on an old app version, or on a device too limited to run the model.

The second pass never logs the text it inspects. However, the case can be logged about the pattern of text that was leaked from the device and detected. The pattern can go through a review process either manually or semi-automatically adapt to the redaction rules for the mobile device to live load the next time it runs. This solution design creates an intelligent adaptive system over time to catch odd/unexpected patterns of user inputs and new shapes of identifiers.

## Tool arguments, tool results and the services context {#sec:pii-tools}

Redacting what the customer types only closes one path across the boundary. As T5 identified (Section \ref{sec:problem-dilemma}), the tools the assistant can use open a second path, and the customer services context (P8) is a third. Table \ref{tbl:pii-routes} sets out how the boundary is held on each of them.

| Route | Identifier going out | Data coming back | What the model sees |
|---|---|---|---|
| System action on the device | The device resolves the surrogate from its vault and calls the business API as the customer | Shown in a prebuilt screen | Nothing |
| Model-executed tool | The tool gateway obtains the real argument through an authenticated channel that does not pass through the model | Reduced to the fields declared for that tool; exact values as slots | Declared fields only |
| Customer services context | None: built ahead of time for the signed-in customer | A short note from items approved for AI use | The note, minimized |

Table: How the data boundary is held on each route a tool can take \label{tbl:pii-routes}

*Arguments.* The model only ever holds `[POLICY_1]`. For a system action that is enough, as the model proposes the action with the surrogate, and the device, which holds the vault, completes it. For a model-executed tool however, the backend needs the real value, and it should not get it by having the device reveal the vault. Instead, the argument is taken from what the backend is already entitled to know, i.e. the signed-in customer's own records, so "my policy" resolves to the customer's policies through their authenticated session instead of the number they typed. If the customer has more than one, the assistant asks which one, using a label that is not an identifier. A typed identifier that does not belong to the signed-in customer is never resolved.

*Results.* Every tool declares which of its fields the model may see. The tool gateway passes those and drops the rest, so a policy lookup can return the benefit name and its limit without the policyholder's name, address or beneficiaries. Fields that must be exact are passed as slots and filled in after the checks (P6). What remains goes through the second pass like any other text.

*The services context.* The note is built from service data that has been approved for AI use, under each service's data class and the customer's consent (R10). It is written to carry no identifiers and no exact values. It is still passed through the second pass before it reaches the model, because a preference or an interest recorded as free text can contain anything.

*Choosing the route.* The rule was given in Section \ref{sec:arch-flow}, where data that only needs to be shown goes by system action, and data the model must reason over goes by a model-executed tool, under the stricter checks of its tier. Experiment E measures what each route costs in task success and what it saves in exposure.

## Limitations and defense in depth {#sec:pii-limits}

None of the layers is assumed to be complete on its own, so they are stacked, and Table \ref{tbl:pii-layers} lists them in the order the data meets them.

| Layer | Where | Catches |
|---|---|---|
| 1. Normalization, rules and model | Device | Identifiers in what the customer types |
| 2. Second pass with leak count | API gateway | What layer 1 missed; text from tools and the services context |
| 3. Declared fields and slots | Tool gateway | Business data the model does not need |
| 4. Output check | Evaluators | Identifiers or unissued surrogates in the reply |
| 5. Masked, short-lived traces; audit by hash | Observability and audit | Retention of whatever still got through |

Table: Layers of protection, in the order the data meets them \label{tbl:pii-layers}

Even with these layers, the design has the following limits.

*Detection is imperfect.* A small model will miss some names and addresses, and the results of this thesis hold for English only. H2 sets a bar, not an absolute guarantee and zero risk.

*Removing identifiers is not anonymization.* A person can be identified from a combination of details none of which is an identifier: a rare condition, a jargon, a metaphor or slang, a small employer, a district [@lison2021anonymisation]. The design keeps such content because the answer needs it. The mitigations are that the model's context is bounded and expires (P1), that nothing conversational is kept on the backend, and that the inference service is asked to retain nothing. The risk is therefore reduced but not eliminated, and redacted conversation is never described as anonymous in this thesis.

*Free text in tool results.* Field allow-lists work for structured data. A free-text field, such as a claim note, may hold identifiers no declaration anticipates. Such fields should not be declared visible to the model; where they must be, they depend on the second pass.

*Photos and files.* The scope of this thesis includes images only as text descriptions (Section \ref{sec:intro-objectives}). A photograph of a document can carry every identifier in this chapter, and redacting it on the device is left to future work (Chapter \ref{sec:future}).

*The device.* The design assumes a device that is not compromised (Section \ref{sec:problem-scope}). The vault and the chat store rely on the operating system's protection, and operating-system backups must be prevented from copying them elsewhere (Chapter \ref{sec:memory}).

*Cost on the device.* The model adds to the size of the app and to the time before a message is sent. Experiments A and D report both.
