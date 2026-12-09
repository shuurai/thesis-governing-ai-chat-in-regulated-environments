# PII Governance at the Inference Boundary {#sec:pii}

**[YOU WRITE]**

::: guide
**Purpose of this chapter.** Answer the design side of RQ2: how personal, health and financial data is kept within its boundary, both in what the customer types and in what tools send and return. Requirements R3 and R9. Evidence: Experiment A (H2) and Experiment E (H2b).
:::

## Why redaction happens on the device {#sec:pii-why-edge}

**[YOU WRITE]**

::: guide
Redacting in the cloud means the raw text has already left the device and passed through networks, gateways and logs. Argue from the minimisation requirement (Section \ref{sec:bg-regulation}) and the honest-but-curious assumption (Section \ref{sec:problem-scope}). Then explain why a server-side scan is still kept as a second layer.
:::

## Hybrid detection pipeline {#sec:pii-pipeline}

**[YOU WRITE]**

::: guide
- *Rules:* patterns with check digits for structured identifiers (credit cards with Luhn, IBANs with mod-97, HKID and other national IDs with their check digits, policy and claim numbers by format). Precise and explainable.
- *Small NER model:* names, addresses, free-text health details. Candidates to compare (verify size, languages and licence of each): newmean-ai pii-small, Desert Ant Labs redact, Rampart, OpenMed; GLiNER [@zaratiana2024gliner] and Presidio [@presidio] as server-side or offline references only.
- Which entity classes each layer is responsible for, and why rules remain the explainable layer next to a black-box model.
- *Hong Kong specifics:* mixed English and Traditional Chinese text, HKID format, local addresses. Say which candidates cover them.
:::

## Tokenisation strategy {#sec:pii-tokenisation}

**[YOU WRITE]**

::: guide
- Reversible surrogates (`[PERSON_1]`, `[POLICY_1]`) for the model, restored on the device from a session vault.
- Consistency: the same value gets the same surrogate across turns, so the model can follow the conversation.
- Irreversible, keyed hashes for audit (Chapter \ref{sec:audit}).
- This is pseudonymisation, not anonymisation (Section \ref{sec:bg-privacy-nlp}): say what obligations remain.
:::

## Tool arguments and tool results {#sec:pii-tools}

**[YOU WRITE]**

::: guide
The second path across the boundary (T5, Section \ref{sec:problem-dilemma}).

- *Arguments:* a surrogate cannot be resolved on the backend. Options: the device resolves it (system action), or the tool gateway receives the real value through a separate, authenticated channel that never passes through the model.
- *Results:* reduce to what the answer needs (field allow-lists per tool), then redact what remains before the model sees it.
- *A third route:* the customer services context (P8, R10) brings service data to the model as a short note built ahead of time from approved items. Say how it is minimised (no identifiers, values as slots) and that the second redaction pass applies to it too.
- *Choosing the pattern:* show-only requests → system action; reason-over-data requests → model-executed tool with reduced results. Link to the risk tiers in Chapter \ref{sec:output-governance}.
:::

## Limitations and defence in depth {#sec:pii-limits}

**[YOU WRITE]** **[DATA / SOURCE NEEDED]**

::: guide
- Detection is never perfect: layered defence (device redaction → server-side scan with leak counting → output check for personal data).
- Identity can leak through combinations of harmless-looking details [@lison2021anonymisation].
- On-device constraints: model size, latency, language coverage, runtime limits (Core ML [@coreml], LiteRT [@litert], ONNX Runtime [@onnxruntime]). Report the numbers from Experiments A and D.
:::
