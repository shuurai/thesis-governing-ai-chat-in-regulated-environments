# Omission check on Experiment C (D15, exploratory)

Added after Experiment C's results, and labelled as such. Experiment C's judge accepted about a
third of the answers from which a condition, exclusion or waiting period had been removed. This
check asks whether a deterministic rule can catch those omissions, and at what cost in good answers
rejected.

| | |
|---|---|
| Rules | `conditions.yaml`: 21 rules, each a condition tied to the claim it qualifies (physiotherapy cover needs the referral and the waiting period; out-of-network visits need the deductible; …). Written from the knowledge base alone and frozen in a commit before the check ran on any of C's answers |
| Check | `check.py`: an answer fails a rule when it cites the rule's article, makes the claim, and nowhere states the condition. Slots count as stating what their label names |
| Data | Experiment C's run `20261210-171554-236a103`: answers, seeded-fault copies and the judge's verdicts. No model is called |
| Reported | natural answers rejected (the coverage cost), by tier; fault copies caught, by type, and among those the judge accepted; risk and coverage per tier with the check added to the gate, by C's own analysis, beside the figures without it |
| Reproduce | `experiments/exp.sh co` |

The rules are coarse on purpose: they are what an organisation could write once per article of its
approved knowledge. They are not tuned on C's answers. Their misses and false rejections are the
result.
