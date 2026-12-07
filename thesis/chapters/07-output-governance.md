# Output Governance: Accuracy, Safety and Evaluators {#sec:output-governance}

**[YOU WRITE]**

::: guide
The most novel part of the thesis: the evaluator threshold problem.
:::

## Output risk categories {#sec:og-risk}

**[YOU WRITE]**

::: guide
Informational, action-routing, transactional (FNOL, payment), recommendation.
:::

## Evaluator design {#sec:og-evaluators}

**[YOU WRITE]**

::: guide
- Rule-based validators (format, citation presence, PII absence).
- Model-based evaluators: a *separate* model validates output against source documents / policy rules.
- Human review for high-risk actions.
:::

## The threshold dilemma {#sec:og-threshold}

**[YOU WRITE]**

::: guide
- 100% pass rate → over-constrained, robotic, loses the LLM advantage.
- Too low → unsafe for regulated use.
- Propose a **risk-tiered acceptance framework**: different pass thresholds per intent category.
:::

**[EXPERIMENT REQUIRED]** Evidence comes from Experiment C (Section \ref{sec:exp-c}).
