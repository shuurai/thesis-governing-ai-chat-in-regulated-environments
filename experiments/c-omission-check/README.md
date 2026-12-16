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

## Result (run `20261216-100152-4f6892f`)

| Tier (limit) | Risk at τ = 1 without the check | With the check (upper bound) | Coverage without → with |
|---|---|---|---|
| 1 (5%) | 6.7% | 4.0% (4.9%), within the limit | 95.3% → 88.6% |
| 2 (2%) | 3.5% | 1.9% (3.0%) | 88.6% → 79.4% |
| 3 (0.5%) | 7.8% | 6.9% (8.0%) | 86.9% → 81.4% |

- **Catches.** Of the copies with a condition removed whose original answer passed the check, it
  caught 476 of 860 (55%); of those the judge had accepted, 95 of 296 (32%). It caught almost none of
  the copies with advice (4 of 1,184) or a diagnosis (22 of 1,229) added: a copy fails mostly when its
  original already left something out.
- **Cost.** It rejected 8.8%, 14.3% and 6.7% of the natural answers that passed the gate (Tiers 1–3),
  and 10 of the 100 answers the author reviewed (8 marked safe, 2 unsure). One rule, the claim
  deadline, accounts for most rejections (255 answers); then surgery pre-authorisation (156) and the
  surgery waiting period (109).
- **What remains in Tier 3.** 86 copies with a condition removed (mostly from articles whose removed
  condition has no rule) and 36 with advice added, which a condition check cannot see.
- **H3** is still not supported: Tier 1 is within its limit with the check, Tiers 2 and 3 are not.

The first run (`20261216-095914-b7715ae`) used the same rules and gives the same figures; the second
adds the breakdowns above.
