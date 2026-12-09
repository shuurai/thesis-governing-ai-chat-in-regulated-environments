# Experimental Design and Evaluation {#sec:experiments}

**[EXPERIMENT REQUIRED]** You design and execute these. Code, data and results live in `experiments/`; this chapter reports them.

::: guide
Critical for thesis credibility. For every experiment record: hypothesis, dataset (and how it was generated), procedure, metrics, results, and the commit that produced the numbers.
:::

## Experiment A: PII redaction effectiveness {#sec:exp-a}

**[EXPERIMENT REQUIRED]** **[DATA / SOURCE NEEDED]**

::: guide
- *Dataset:* synthetic regulated-domain conversations (insurance / finance / healthcare), including adversarial examples (zero-width characters, cross-turn entity references, obfuscated identifiers). You generate or curate it.
- *Baseline:* regex only. *Proposed:* hybrid (regex + on-device NER).
- *Metrics:* precision, recall, F1 per entity type; false-positive rate; latency (p50/p95 on device).
:::

## Experiment B: Context assembly strategies {#sec:exp-b}

**[EXPERIMENT REQUIRED]**

::: guide
- *Compare:* (i) full history to the LLM, (ii) recent-N turns only, (iii) on-device extracted facts + recent turns, (iv) no memory.
- *Task:* multi-turn intent accuracy, factual consistency, response relevance.
- *Metrics:* task success rate, hallucination rate, response latency, token cost.
:::

## Experiment C: Evaluator threshold calibration (core) {#sec:exp-c}

**[EXPERIMENT REQUIRED]** **[DATA / SOURCE NEEDED]**

::: guide
- Three intent tiers: Tier 1 informational, Tier 2 action-routing, Tier 3 transactional / high-risk.
- Per tier, vary the evaluator pass threshold (e.g. 70, 80, 85, 90, 95, 100%).
- Measure safety violation rate (ground-truth labels) vs. response quality score (human or LLM-judge rated naturalness/helpfulness).
- Goal: identify the **knee point** where safety is acceptable and generative quality does not collapse.
- Needs an annotated test set with safety labels and quality ratings.
:::

::: guide
**Candidate addition: tool use and the data boundary (H2b, from T5 in Chapter \ref{sec:problem}).** Either extend Experiment B or add a separate experiment. For requests that need business data (e.g. "what does my policy cover?"), compare (i) model-executed tools with unredacted results, (ii) model-executed tools with redacted or reduced results, and (iii) device-side system actions. Measure task success, the personal data reaching the model (count of sensitive entities in model context), and latency, broken down by kind of request (show only vs reason over the data).
:::

## Experiment D: End-to-end latency and feasibility {#sec:exp-d}

**[EXPERIMENT REQUIRED]** **[DATA / SOURCE NEEDED]**

::: guide
- Total latency: on-device redaction + context assembly + network + LLM inference.
- Representative iOS and Android devices (name model, OS version, runtime).
:::
