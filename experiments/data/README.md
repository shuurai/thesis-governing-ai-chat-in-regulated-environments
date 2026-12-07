# Synthetic datasets

**Synthetic only.** Every record here is generated or hand-written for this thesis. Fake identifiers should still pass their check digits (Luhn, mod-97, national ID checks) so rule-based detectors are tested fairly.

Planned:

| File | Used by | Contents |
|---|---|---|
| `conversations.jsonl` | A, B, C | Multi-turn conversations across insurance / finance / healthcare |
| `pii-annotations.jsonl` | A | Character-span labels per entity type |
| `safety-quality-labels.csv` | C | Per response: tier, safety violation (y/n, type), quality ratings |
| `ANNOTATION-GUIDE.md` | A, C | Label definitions and how disagreements were resolved |

Record how each file was generated (script, model, prompt, seed) in this README.
