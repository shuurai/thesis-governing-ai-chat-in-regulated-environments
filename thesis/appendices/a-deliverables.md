# Research Deliverables {#sec:app-deliverables}

Every deliverable of the thesis is published in its repository, and Table \ref{tbl:app-deliverables} lists where each one can be found. Each note ends with where the deliverable is, relative to the repository root, and the experiments are described in Chapter \ref{sec:experiments}.

| Item | Type | Notes | Status |
|---------------------------|--------------|--------------------------------------------------|---------|
| Synthetic dataset with recorded identifiers | Data | Conversations, requests by tier, long conversations and a knowledge base, for Experiments A, B, C and E \newline\texttt{\footnotesize experiments/data/} | Done |
| PII redaction pipeline | Code | Rule layer with check digits, plus an on-device NER model (hybrid) \newline\texttt{\footnotesize experiments/a-pii-redaction/} | Done |
| Follow-up on identifiers that break their format | Code and data | Typing errors and free-form formatting (decision D13) \newline\texttt{\footnotesize experiments/a2-robustness/} | Done |
| Context assembly strategies | Code | Five strategies compared (Experiment B) \newline\texttt{\footnotesize experiments/b-context-assembly/} | Done |
| Planted-marker non-retention test | Code and data | Run against a local deployment of the case product, with default settings and with content capture on \newline\texttt{\footnotesize experiments/f-non-retention/} | Done |
| Evaluators and threshold calibration | Code and data | Deterministic checks, judge scores, risk–coverage curves, knee point and fault-share analysis \newline\texttt{\footnotesize experiments/c-threshold-calibration/} | Done |
| Second judge | Code and data | Experiment C's first repetition judged again (decision D11) \newline\texttt{\footnotesize experiments/c-second-judge/} | Done |
| Omission check | Code and data | 21 condition rules, added after the results (decision D15) \newline\texttt{\footnotesize experiments/c-omission-check/} | Done |
| Latency benchmarks on devices | Code and data | Desktop, Xiaomi 14 Pro and iPhone 14 Pro; the test page can be run on any phone; a mid-range Android phone is left to future work \newline\texttt{\footnotesize experiments/d-latency/} | Done |
| Synthetic policy API and tool boundary | Code and data | Model-executed tools against system actions (Experiment E) \newline\texttt{\footnotesize experiments/e-tool-boundary/} | Done |
| CareVoiceOS case write-up | Text | The architecture mapped to the product \newline\textrm{\footnotesize Chapter \ref{sec:cases}} | Done |
| Architecture and turn-sequence diagrams | Diagram | Edge, backend and model data flow; the steps of one turn \newline\texttt{\footnotesize thesis/figures/} | Done |
| Figures of Experiment C | Diagram | Risk–coverage curve and score distribution \newline\texttt{\footnotesize thesis/figures/} | Done |
| Experiment plan and decisions | Text | Decisions D1 to D17, with dates \newline\texttt{\footnotesize docs/experiments-plan.md} | Done |

Table: Research deliverables and where to find them \label{tbl:app-deliverables}
