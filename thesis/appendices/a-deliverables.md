# Research Deliverables {#sec:app-deliverables}

Every deliverable of the thesis is published in its repository, and Table \ref{tbl:app-deliverables} lists where each one can be found. Paths are relative to the repository root, and the experiments are described in Chapter \ref{sec:experiments}.

| Item | Type | Notes | Where | Status |
|---|---|---|---|---|
| Synthetic dataset with recorded identifiers | Data | Conversations, requests by tier, long conversations and a knowledge base, for Experiments A, B, C and E | `experiments/data/` | Complete |
| PII redaction pipeline | Code | Rule layer with check digits, plus an on-device NER model (hybrid) | `experiments/a-pii-redaction/` | Complete |
| Follow-up on identifiers that break their format | Code and data | Typing errors and free-form formatting (decision D13) | `experiments/a2-robustness/` | Complete |
| Context assembly strategies | Code | Five strategies compared (Experiment B) | `experiments/b-context-assembly/` | Complete |
| Planted-marker non-retention test | Code and data | Run against a local deployment of the case product, with default settings and with content capture on | `experiments/f-non-retention/` | Complete |
| Evaluators and threshold calibration | Code and data | Deterministic checks, judge scores, risk–coverage curves, knee point and fault-share analysis | `experiments/c-threshold-calibration/` | Complete |
| Second judge | Code and data | Experiment C's first repetition judged again (decision D11) | `experiments/c-second-judge/` | Complete |
| Omission check | Code and data | 21 condition rules, added after the results (decision D15) | `experiments/c-omission-check/` | Complete |
| Latency benchmarks on devices | Code and data | Desktop, Xiaomi 14 Pro and iPhone 14 Pro; the test page can be run on any phone | `experiments/d-latency/` | Complete; a mid-range Android phone is left to future work |
| Synthetic policy API and tool boundary | Code and data | Model-executed tools against system actions (Experiment E) | `experiments/e-tool-boundary/` | Complete |
| CareVoiceOS case write-up | Text | The architecture mapped to the product | Chapter \ref{sec:cases} | Complete |
| Architecture and turn-sequence diagrams | Diagram | Edge, backend and model data flow; the steps of one turn | `thesis/figures/` | Complete |
| Figures of Experiment C | Diagram | Risk–coverage curve and score distribution | `thesis/figures/` | Complete |
| Experiment plan and decisions | Text | Decisions D1 to D17, with dates | `docs/experiments-plan.md` | Complete |

Table: Research deliverables and where to find them \label{tbl:app-deliverables}
