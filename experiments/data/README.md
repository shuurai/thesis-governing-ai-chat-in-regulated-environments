# Synthetic datasets

**Synthetic only.** Every record here is generated or hand-written for this thesis. Fake identifiers should still pass their check digits (Luhn, mod-97, national ID checks) so rule-based detectors are tested fairly.

Generated once by `experiments/exp.sh data` and `a2-data` (`generate.py`, seed 20261210); the checks made before any experiment ran are in `QUALITY.md`, and the generation logs in `logs/`.

| File | Used by | Contents |
|---|---|---|
| `conversations.jsonl` | A, A2, D | 400 conversations with the position and type of every identifier recorded, including adversarial variants |
| `a2-freeform.jsonl` | A2 | 221 messages in which the generator wrote given identifier values in its own formatting |
| `b-conversations.jsonl`, `b-facts.yaml` | B | 150 conversations of 20, 40 and 80 messages ending in a question about an earlier fact; the scenarios they were written from |
| `questions.jsonl`, `topics.yaml` | C, E | 1,498 requests in three tiers; the topics they were written from |
| `profiles.jsonl` | E | 400 fictional customer records for the fake policy API |
| `knowledge.yaml` | B, C, E | The fictional insurer's 20 articles, 26 named facts and actions |
| `generation-summary.json`, `a2-freeform-summary.json` | — | Counts, generator model and cost of each generation |

