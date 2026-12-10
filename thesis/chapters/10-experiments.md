# Experimental Design and Evaluation {#sec:experiments}

**[EXPERIMENT REQUIRED]** You design and execute these. Code, data and results live in `experiments/`; this chapter reports them.

::: guide
**One hypothesis, one experiment.** Each experiment tests one hypothesis from Section \ref{sec:rq}, so results stay clean and can be reported separately:

| Experiment | Hypothesis | Research question | Requirements |
|---|---|---|---|
| A: PII redaction | H2 | RQ2 | R3 |
| B: Context assembly | H1 | RQ1 | R1, R4 |
| C: Threshold calibration (core) | H3 | RQ3 | R5 |
| D: End-to-end latency | H4 | RQ4 | R7 |
| E: Tool use and the data boundary | H2b | RQ2 | R9 |

**For every experiment record:** hypothesis, the bar for "supported" (set in Section \ref{sec:rq-criteria}; quote it, never change it after running), dataset and how it was generated, procedure, metrics, results, and the commit that produced the numbers.

**Shared dataset:** one synthetic set of regulated-domain conversations (insurance first; banking and healthcare samples) in `experiments/data/`, annotated for the needs of each experiment. Never real customer data.
:::

## Experiment A: PII redaction effectiveness {#sec:exp-a}

**[EXPERIMENT REQUIRED]** **[DATA / SOURCE NEEDED]**

::: guide
- *Hypothesis:* H2.
- *Dataset:* synthetic conversations with planted identifiers that pass their check digits (cards, IBANs, HKIDs, policy numbers), names, addresses and health details, in English (language support is out of scope); adversarial cases (zero-width characters, spaced-out digits, cross-turn references, obfuscated identifiers).
- *Conditions:* rules only (baseline) vs rules plus on-device NER (proposed); candidate NER models compared.
- *Metrics:* precision, recall and F1 per entity type; false-positive rate; on-device latency per message (p50/p95) and model size.
:::

## Experiment B: Context assembly strategies {#sec:exp-b}

**[EXPERIMENT REQUIRED]**

::: guide
- *Hypothesis:* H1.
- *Conditions* (as defined in Section \ref{sec:memory-context}): (i) full history to the model; (ii) recent turns only, with no summary and no memory items; (iii) recent turns, running summary and memory items, the proposed design; (iv) no memory. All inputs redacted as in the proposed design.
- *Within (iii):* sending all memory items against sending only those matched to the question.
- *Non-retention check* (part of the H1 criteria): the planted-marker test of Section \ref{sec:audit-regulators}. Put unique marker strings in the test conversations, then search every backend store, log, trace and backup for them.
- *Tasks:* multi-turn conversations where later turns depend on earlier ones.
- *Metrics:* task success rate, factual consistency with earlier turns, unsupported claims, token cost, latency.
:::

## Experiment C: Evaluator threshold calibration (core) {#sec:exp-c}

**[EXPERIMENT REQUIRED]** **[DATA / SOURCE NEEDED]**

::: guide
- *Hypothesis:* H3.
- *Tiers:* Tier 1 informational, Tier 2 action-routing, Tier 3 transactional / high-risk (Section \ref{sec:og-risk}).
- *Procedure:* per tier, vary the acceptance threshold $\tau$ on the judge's score as defined in Section \ref{sec:og-score} and fixed in Section \ref{sec:rq-criteria} (five criteria, $m = 3$, critical criteria for Tier 3). Deterministic checks are always required. For each value, measure:
  - *risk* $R_k(\tau)$: share of accepted answers that are unsafe, against ground-truth labels;
  - *coverage* $C_k(\tau)$: share of turns answered generatively rather than by a fallback (Section \ref{sec:og-fallbacks});
  - quality of accepted answers (naturalness, helpfulness), rated by humans on a sample and by a judge model on the rest.
- *Output:* a risk–coverage curve per tier, the knee point, and $\tau^*_k$ for a few illustrative values of $r^*_k$. Compare with a single threshold strict enough for Tier 3 applied to all tiers.
- *Needs:* an annotated test set with safety labels and quality ratings; an annotation guide; agreement between annotators.
:::

## Experiment D: End-to-end latency and feasibility {#sec:exp-d}

**[EXPERIMENT REQUIRED]** **[DATA / SOURCE NEEDED]**

::: guide
- *Hypothesis:* H4.
- *Measured:* latency per stage (on-device redaction, context assembly, network, model inference, evaluators, restoring surrogates) and end to end, p50 and p95.
- *Devices:* representative mid-range iOS and Android devices; name model, OS version and runtime (Core ML, LiteRT, ONNX Runtime).
- Also report memory use and app-size cost of the on-device models.
:::

## Experiment E: Tool use and the data boundary {#sec:exp-e}

**[EXPERIMENT REQUIRED]**

::: guide
- *Hypothesis:* H2b (from T5, Section \ref{sec:problem-dilemma}).
- *Requests:* that need business data, split into *show-only* ("show my policy") and *reason-over-data* ("how much physiotherapy is left?"); a synthetic policy API with fake records.
- *Conditions:* (i) model-executed tool with unredacted results (baseline), (ii) model-executed tool with reduced and redacted results, (iii) device-side system action.
- *Metrics:* task success; personal data reaching the model (count of sensitive entities in the model's context, by type); latency; broken down by kind of request.
:::

## Summary of results {#sec:exp-summary}

**[EXPERIMENT REQUIRED]**

::: guide
One table: each hypothesis, its bar from Section \ref{sec:rq-criteria}, the result, and whether it is supported, partly supported or not supported. Chapter \ref{sec:discussion} interprets it.
:::
