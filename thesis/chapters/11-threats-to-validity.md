# Threats to Validity {#sec:threats}

**[YOU WRITE]**

::: guide
A common structure is four kinds of validity. For each threat, say how it was mitigated and what remains.

**Construct validity** (do the measures capture what is claimed?)

- "Unsafe" and "quality" labels depend on the annotation guide; report agreement between annotators.
- Counting sensitive entities in the model's context (Experiment E) measures exposure, not harm.
- Coverage depends on how the fallback ladder is defined (Section \ref{sec:og-fallbacks}).

**Internal validity** (are the effects caused by what is claimed?)

- LLM-as-judge biases [@zheng2023judge]; self-preference is reduced by using a different model [@panickssery2024self], but models from the same family may share blind spots.
- Model versions change over time; record exact versions and dates.

**External validity** (does it generalise?)

- Synthetic conversations may not reflect real customers, especially how people actually write identifiers and health details.
- Languages: results hold for English and the languages the chosen models support natively; they say nothing about other languages, including Chinese unless a chosen model supports it.
- Hong Kong focus: other jurisdictions weigh retention, erasure and AI oversight differently.
- Thresholds are organisation-specific: the method transfers; the values of $r^*_k$ and $\tau^*_k$ do not.
- On-device results depend on the devices tested and on model and runtime versions.
- Insurance first; banking and healthcare are sketches, not evaluations.

**Conclusion validity** (are the conclusions supported by the data?)

- Sample sizes, repeated runs (LLM outputs vary between runs), and confidence intervals.

**The author's position.** The author works on the products used as the primary case (Chapter \ref{sec:cases}). Say so plainly, and describe what guards against bias: hypotheses and success bars committed before the experiments, synthetic data and code in the public repository, and outside reviewers (see `CONTRIBUTING.md`).
:::
