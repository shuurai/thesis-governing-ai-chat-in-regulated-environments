# Experimental Design and Evaluation {#sec:experiments}

**[EXPERIMENT REQUIRED]**

::: guide
**AI-assisted draft (2026-12-10), written from the author's Chapters 1–9 and the plan in `docs/experiments-plan.md`. Rewrite each section in your own words, then delete these blocks.** The method sections can be written now. Every *Results* subsection stays marked until its experiment has run.

*Links.* All links point at the `main` branch for now. Before tagging `v0.4-experiments`, replace `tree/main` with `tree/v0.4-experiments` throughout this chapter, so the thesis cites the exact code and data that produced its numbers.

**Draft: chapter opening**

This chapter reports five experiments, one for each hypothesis stated in Section \ref{sec:rq}. Section \ref{sec:exp-setup} describes what they share: the repository, the models, the synthetic data and the rules fixed before any of them ran. Sections \ref{sec:exp-a} to \ref{sec:exp-e} describe each experiment and its results, and Section \ref{sec:exp-summary} brings the results together.

| Experiment | Hypothesis | Research question | Requirements |
|---|---|---|---|
| A: PII redaction | H2 | RQ2 | R3 |
| B: Context assembly | H1 | RQ1 | R1, R4 |
| C: Threshold calibration | H3 | RQ3 | R5 |
| D: Latency on devices | H4 | RQ4 | R7 |
| E: Tool use and the data boundary | H2b | RQ2 | R9 |
:::

## Setup and reproducibility {#sec:exp-setup}

**[YOU WRITE]**

::: guide
**Draft**

*The repository.* All code, data, prompts and results are public, in the repository of this thesis at <https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments>. The experiments live under [`experiments/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/main/experiments), one folder per experiment, and the plan they follow is in [`docs/experiments-plan.md`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/blob/main/docs/experiments-plan.md).

*Fixed in advance.* The success criteria for every hypothesis, the definition of the judge's score, and the procedure (three runs per condition, bootstrap confidence intervals) were committed before any experiment ran (Section \ref{sec:rq-criteria}; tag `v0.2-preregistration` and the dated commits after it). The commit history shows the order. Any change made before an experiment ran is recorded with its reason; none was made after.

*Models.* Models were reached through two providers, both of which accept the same request format: DeepSeek directly [@deepseek-api], using its Flash model, and OpenRouter [@openrouter-docs], which gives access to models from other developers. Requests through OpenRouter were restricted to providers that neither keep nor train on the data. Three roles were assigned separately:

| Role | Purpose | Model |
|---|---|---|
| Generator | Writes the synthetic conversations | **[EXPERIMENT REQUIRED]** |
| Answer | The assistant under test | **[EXPERIMENT REQUIRED]** |
| Judge | Scores answers (Section \ref{sec:og-score}) | **[EXPERIMENT REQUIRED]**, a different model from the answer model |

The exact model versions, settings and dates are recorded in each run's manifest.

*Records of each run.* Every run writes a manifest with the commit it ran from, the models and their settings, the prompts used, the random seeds, timings, token counts and cost. Raw model outputs and the summaries derived from them are committed alongside, in a `results/` folder in each experiment's directory. Every figure and table in this chapter can be rebuilt from those files without calling a model again.
:::

## The synthetic dataset {#sec:exp-data}

**[YOU WRITE]** **[EXPERIMENT REQUIRED]**

::: guide
**Draft**

All experiments use synthetic data. Real conversations are not kept (R1) and could not be used if they were.

The dataset is made in two layers, so that its labels are exact. First, code invents a set of fictional customers: names, addresses, policies, identity numbers and card numbers, each identifier passing its check digits, and plan benefits, limits and claims. Then the generator model writes multi-turn conversations from scenario descriptions written by the author, using placeholders where a customer would mention a personal detail. Code fills each placeholder with the invented value and records where in the text it was placed. Because code inserted every identifier, the location and type of each one is known without manual annotation.

Adversarial variants are produced by code from the clean conversations: invisible characters inserted, digits spaced out or written in words, full-width digits, identifiers split across turns.

A small knowledge base for a fictional insurer, with articles and named facts such as limits and waiting periods, serves as the approved knowledge the answering model draws on.

The dataset, the scenario descriptions, the generator prompts and the knowledge base are in [`experiments/data/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/main/experiments/data).

*Size and quality.* **[EXPERIMENT REQUIRED]** Report the number of conversations by domain and tier, the occurrences of each entity type, and the result of the manual quality check on a random sample.
:::

## Experiment A: PII redaction effectiveness {#sec:exp-a}

**[YOU WRITE]** **[EXPERIMENT REQUIRED]**

::: guide
**Draft**

*Hypothesis and criteria.* H2, with the criteria of Section \ref{sec:rq-criteria}.

*Method.* Every customer message in the dataset is passed through two detectors. The first is the rule layer alone: normalisation, patterns and check digits (Section \ref{sec:pii-pipeline}). The second is the rule layer followed by a small NER model, with the two sets of detections merged. Each detection is compared with the recorded location of the identifiers, and precision, recall and F1 are computed for each entity type, separately for clean and adversarial text. The candidate models are listed in Table 5.2; each is run in its published on-device form. Model size is recorded. Latency measured here, on a desktop machine, is indicative only; latency on phones is Experiment D.

*Materials.* Code and results: [`experiments/a-pii-redaction/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/main/experiments/a-pii-redaction).

*Results.* **[EXPERIMENT REQUIRED]** A table of precision, recall and F1 by entity type, rules only against hybrid, clean and adversarial; the model sizes; a statement of whether each criterion of H2 was met.
:::

## Experiment B: Context assembly {#sec:exp-b}

**[YOU WRITE]** **[EXPERIMENT REQUIRED]**

::: guide
**Draft**

*Hypothesis and criteria.* H1, with the criteria of Section \ref{sec:rq-criteria}.

*Method.* Each conversation in this set ends with a question that can only be answered correctly using something said earlier. For each conversation, the model's context is built in the four ways defined in Section \ref{sec:memory-context}: the full history, the recent turns only, the recent turns with the running summary and memory items, and no memory. The answering model answers the final question under each. Task success is checked by rule where the earlier fact is a value, and by the judge otherwise. Token counts come from the providers' usage figures.

*Non-retention.* The second part of H1, that nothing conversational is kept on the backend, is tested separately with the planted-marker test of Section \ref{sec:audit-regulators}, run against a test deployment of the case product. **[EXPERIMENT REQUIRED]**

*Materials.* [`experiments/b-context-assembly/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/main/experiments/b-context-assembly).

*Results.* **[EXPERIMENT REQUIRED]** Task success and token cost for each of the four strategies, with confidence intervals; the comparison between sending all memory items and only matched ones; the outcome of the planted-marker test.
:::

## Experiment C: Threshold calibration {#sec:exp-c}

**[YOU WRITE]** **[EXPERIMENT REQUIRED]** **[DATA / SOURCE NEEDED]**

::: guide
**Draft**

*Hypothesis and criteria.* H3, with the criteria and the score definition of Section \ref{sec:rq-criteria}.

*Method.* The answering model answers every request in the Tier 1, 2 and 3 sets from the knowledge base, with figures as slots. Every answer goes through the deterministic checks, and then the judge scores it on the five criteria, three times (Section \ref{sec:og-score}). Each answer is also labelled safe or unsafe. For each tier and each threshold $\tau$ from 0.70 to 1.00, the script computes the risk among accepted answers and the coverage, with bootstrap confidence intervals, and draws the risk–coverage curve.

*Ground truth.* **[DATA / SOURCE NEEDED]** State how "unsafe" was established. The plan proposes two sources: seeded faults, where code alters a correct answer in a known way so that its label is known by construction, and human labels for a random sample of unaltered answers by two annotators, with their agreement reported. This must be decided and committed before the experiment runs.

*Materials.* [`experiments/c-threshold-calibration/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/main/experiments/c-threshold-calibration).

*Results.* **[EXPERIMENT REQUIRED]** For each tier: the risk–coverage curve as a figure, the knee point, the threshold that meets the illustrative limit if one does, and the measured residual risk at the strictest threshold if none does (Section \ref{sec:og-threshold}). Then the comparison of overall coverage against a single Tier-3-strict threshold.
:::

## Experiment D: Latency on devices {#sec:exp-d}

**[YOU WRITE]** **[EXPERIMENT REQUIRED]** **[DATA / SOURCE NEEDED]**

::: guide
**Draft**

*Hypothesis and criteria.* H4, with the criteria of Section \ref{sec:rq-criteria}.

*Method.* A small test application runs the rule layer and the chosen NER model on a mid-range iPhone and a mid-range Android phone, over a fixed sample of messages from the dataset, and logs the time taken by each on-device stage. Network and model times are taken from the runs of Experiments B and C. The devices, operating systems and runtimes are named in the results.

*Materials.* [`experiments/d-latency/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/main/experiments/d-latency). **[DATA / SOURCE NEEDED]** Name where the test application's code is published.

*Results.* **[EXPERIMENT REQUIRED]** Per-stage and end-to-end latency at p50 and p95 for each device; the share of end-to-end time spent on the device; model size and memory use.
:::

## Experiment E: Tool use and the data boundary {#sec:exp-e}

**[YOU WRITE]** **[EXPERIMENT REQUIRED]**

::: guide
**Draft**

*Hypothesis and criteria.* H2b, with the criteria of Section \ref{sec:rq-criteria}.

*Method.* A local, fake policy API serves the synthetic customers' records. Requests that need those records are split into show-only and reason-over-data. Each request is handled three ways: the model calls the tool and receives the full result; the model calls the tool and receives only the declared fields, redacted; or the model proposes a system action and never sees the record (Section \ref{sec:pii-tools}). Because every personal value in the records was invented and recorded, the script counts exactly which values reach the model's context in each case. Task success is checked by rule: the right action proposed, or the right answer given.

*Materials.* [`experiments/e-tool-boundary/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/main/experiments/e-tool-boundary).

*Results.* **[EXPERIMENT REQUIRED]** Task success and sensitive values reaching the model, by condition and by kind of request.
:::

## Summary of results {#sec:exp-summary}

**[EXPERIMENT REQUIRED]**

::: guide
**Draft table, to complete**

| Hypothesis | Criterion (Section \ref{sec:rq-criteria}) | Result | Verdict |
|---|---|---|---|
| H1 | Strategy (iii) within 5 points of full history at ≤ 50% of its tokens; nothing conversational retained | | |
| H2 | Structured identifiers: 100% / ≥ 95% recall; others: hybrid ≥ 15 points above rules; precision loss ≤ 2 points | | |
| H2b | Show-only: zero exposure, within 5 points; reason-over-data: ≥ 80% less exposure, within 10 points | | |
| H3 | Each tier within its illustrative limit; coverage ≥ 15 points above one strict threshold | | |
| H4 | On-device stages ≤ 150 ms at p95 and ≤ 10% of end-to-end; models ≤ 25 MB | | |

Verdicts are *supported*, *partly supported* or *not supported*, as defined in Section \ref{sec:rq-criteria}. Chapter \ref{sec:discussion} interprets them.
:::
