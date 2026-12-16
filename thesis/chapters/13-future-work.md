# Future Work {#sec:future}

**[YOU WRITE]**

::: guide
Keep each item tied to a limitation or open point found earlier, so future work reads as a consequence of this thesis rather than a wish list.

- **Voice input**, and image input beyond conversion to text, with redaction on the device (out of scope per Section \ref{sec:intro-objectives}).
- **Cross-device memory** with keys only the customer holds (if not covered in Section \ref{sec:memory-cross-device}).
- **Language support** (out of scope here): rules and an on-device model for the languages of each market, for Hong Kong Traditional Chinese and mixed Chinese–English text, and insurance-specific labels (policy, claim, beneficiary). Models trained on synthetic and approved data only.
- **Adaptive thresholds** that adjust to real-time risk signals, and how to keep them auditable.
- **Regulator reporting generated from the audit trail.**
- **Mapping to the Insurance Authority's AI governance framework** once published [@ia-ai-news2026].
- **Evaluation on real usage** under a governed research protocol, to test the external validity limits in Chapter \ref{sec:threats}.

*From the experiments (TODO: keep, merge or drop as the chapter is written).*

- **TODO: finish Experiment D on phones.** Measure an iPhone 14 and a mid-range Android phone with the published page (Section \ref{sec:exp-d}); then native runtimes (Core ML, LiteRT, ONNX Runtime Mobile) inside an app, memory use, and sustained use (heat and battery), none of which a browser page measures.
- **TODO: identifiers that break their format.** The rule layer misses most identifiers with a typing error, because the check digit then fails, and it is case-sensitive (Experiment A's follow-up). Tolerant matching, for example treating a near-valid identifier in an identifier's context as an identifier, and its cost in over-redaction.
- **TODO: checking omissions in answers.** The judge accepted a third of the answers from which a condition, exclusion or waiting period had been removed, and two judges disagreed most on completeness (Experiment C). A first deterministic check of conditions tied to claims caught about half of the omissions but rejected 7% to 14% of good answers (Section \ref{sec:exp-c}). Open: rules written and tested against real answers, conditions recorded with the approved knowledge itself, a check for advice, which no condition rule sees, and judges calibrated on completeness.
- **TODO: a second annotator** for the review of Experiment C's answers, with agreement reported, as the plan first proposed.
- **TODO: choosing memory items.** Sending only the memory items that match the question did worse than sending all of them (Experiment B); better selection, or a budget for items, before their number grows.
- **TODO: captured content.** With content capture on, the outputs of model calls were kept as written and repeated what the customer wrote (the non-retention test). Masking customer text on the way out of a captured call as well as on the way in, and an expiry for every copy a trace service keeps.
- **TODO: keyed fingerprints.** The turn record's hash of each question and answer is not keyed, so a guessed message can be confirmed against it; a hash keyed with a tenant secret keeps its purpose without that.
:::
