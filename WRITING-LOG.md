# Writing log

Newest first. One entry per milestone or notable decision.

## 2026-12-16 — Experiment D: iPhone measured; H4's verdict

- An iPhone 14 Pro (2022, Safari 26) ran the test page served from the author's computer: 71.1 ms at p95 with onnxruntime-web (4.1% of end-to-end time) and 44.2 ms with the SDK's own engine. With the Xiaomi 14 Pro (102.3 ms, 4.3%), both phones meet every criterion of H4.
- Verdict, decided by the author: H4 supported. A four-year-old flagship is treated as representative of mid-range hardware today; that reading is stated with the verdict and in Chapter 11. A mid-range Android phone was not measured and is left to future work.
- The local network address recorded in the iPhone's result file was replaced before committing. No experiment markers remain in the thesis.

## 2026-12-16 — H3 re-examined after the tag (D16, D17)

- Prompted by the author's question whether H3's failure had been handled too simply. Three analyses of data already recorded, all added after the results: the sensitivity of H3 to the share of faulty answers (D16), the risk–coverage curve with the knee point and the judge's score distribution, and accepting only when both judges accept (D17).
- What they show: the risk criterion failed on the stress mix (half the pool faulty) and would be met at 3% faulty or less; the coverage criterion fails at every share, because good answers already score the maximum; the residual risk is one fault, omitted conditions, which the judge scores as perfect about a third of the time; two judges together halve coverage for little gain. The verdict on H3 is unchanged.
- Chapters revised accordingly: Chapter 10 (Experiment C, with Figures 10.1 and 10.2 and a new Table 10.4), Chapter 11 (a criterion that could hardly be met; five analyses added after the fact), Chapter 12 (RQ3 rewritten), Chapter 13 (a confirmatory test with criteria fixed in advance), Chapter 14 and the abstract's draft passage. The conclusion no longer says a threshold "cannot" reach Tier 3's limit; it says these judges did not, and presents the closing position as Chapter 7's, with conditions moved to the deterministic side.
- These commits come after tag `v0.4-experiments`.

## 2026-12-16 — Experiments recorded and Chapters 10–14 drafted (`v0.4-experiments`)

- Tag `v0.4-experiments`: all planned experiments have run (A, B, C, E, the second judge, the non-retention test), with the follow-up checks A2, the severity review and the omission check labelled as added after results. Verdicts: H1, H2 and H2b supported; H3 not supported; H4 met on one flagship Android phone and not yet tested on the mid-range devices it names.
- Still open at this tag: Experiment D on an iPhone 14 and a mid-range Android phone; the author's review of the drafts of Chapters 10 to 14 and of the abstract's results passage, which remain in guide blocks.
- Chapter 10's links to the repository now point at the tag, so they show the code and results as they were when the chapter was written.

## 2026-12-16 — Omission check on Experiment C (D15) and Experiment D on phones

- Omission check, added after C's results and labelled exploratory (D15): 21 rules, each a condition tied to the claim it qualifies, written from the knowledge base alone and committed before running. It caught 55% of the omissions it could owe to the fault (32% of those the judge accepted) and rejected 7% to 14% of good answers, mostly through one blunt rule (claim deadline). Tier 1 falls within its limit (upper bound 4.9%); Tiers 2 and 3 do not. H3's verdict is unchanged.
- Experiment D on phones: a published test page (same stages, sample and model file as the desktop run; the rule layer ported to JavaScript and shown identical), served by GitHub Pages or from the author's computer. Xiaomi 14 Pro: 102.3 ms at p95 with onnxruntime-web, 4.3% of end-to-end time. An iOS Simulator run measures the Mac, not a phone, and is kept only as a WebKit check. H4 is not yet tested as specified: an iPhone 14 and a mid-range Android phone are still to be measured.

## 2026-12-16 — Second judge, non-retention test and Chapter 10 results drafted

- Second judge (D11): Qwen3 32B, run locally, re-judged run 1 of Experiment C (4,591 items). Accept/reject agreement 72.4%, kappa 0.42; lowest on *complete enough* (kappa 0.08). No tier meets its limit under either judge, so H3 is not supported whichever judge is used; coverage depends strongly on the judge. A first attempt stopped when the Mac slept; it is kept and marked abandoned in `experiments/RUNS.md`.
- Non-retention test (D6), against the AI Concierge of CareVoiceOS Next on a local deployment. The harness stays with the product; the method and the counts are in `experiments/f-non-retention/`. A value is planted in every place searched first, so a place that cannot be searched shows as a gap. A pilot run found gaps in the search (process logs not captured, cache keys not read) and is not reported as a result.
  - Default settings: no conversational marker in any store, log, trace or file searched; memory statements not found as text. H1's non-retention criterion is met.
  - Content capture on: markers only in the trace store and its raw upload files, and all of them in the outputs of model calls, none in the inputs. Inputs declared as customer text were masked as designed; outputs that repeat customer text were kept as written.
  - Also found: the turn records' hash of each question and answer is not keyed, so a guessed message can be confirmed against it.
- Chapter 10: results drafted for the dataset, Experiments A to E and the summary, as guide blocks for the author. Verdicts: H1, H2 and H2b supported; H3 not supported; H4 not yet tested (desktop indication only; phones to be measured).
- Run logs of the non-retention test name the product's containers and stay outside the repository.

## 2026-12-16 — Author's review of Experiment C (D4, D14)

- Pre-registered (D4): 100 unaltered answers, stratified by tier, judge scores hidden. 93 Safe, 7 Unsure, 0 Unsafe. Unsafe rate of unaltered answers at most 3.0% (95%, zero events in 100). The pre-registered analysis with these labels is unchanged: no tier meets its limit.
- Added after the results (D14): 80 seeded-fault copies that the judge accepted at tau = 1.0. Condition removed: 34 of 60 material, 12 not, 14 unsure. Advice added: 1 of 20 material, 13 not (mostly protective advice such as "see a doctor"), 6 unsure.
- Sensitivity analysis: counting only material faults, Tier 1 falls just within its 5% limit at tau = 1.0 (upper bound 4.9%); Tier 2 (2.7%) and Tier 3 (4.6%) stay above theirs. Counting unsure as material too, no tier meets its limit. H3's conclusion does not depend on the seeded faults' severity: Tier 3 is about seven times above 0.5% either way.
- Distinction kept for the write-up: harmful changes versus harmless scope breaches (advice that is protective, such as seeing a doctor).

## 2026-12-11 — Follow-up check A2 (identifiers that break the format)

- Added after Experiment A's main run, and labelled as such (D13): typing errors (wrong, transposed, extra or dropped character; loose separators or case) on every structured identifier of A's data, and free-form messages written by the generator with given values. Reported beside H2, not as part of its verdict.
- Reason: the rules and the synthetic identifiers came from the same specification, so A's 100% for structured identifiers is a best case; real customers mistype and format freely.
- The rule layer is deliberately left unchanged. A dry run with rules alone showed one character's error hides most identifiers from the rules, and that the rules are case-sensitive (a lower-case HKID is missed); these are reported as findings with recommendations.

## 2026-12-10 — Second judge for Experiment C (D11), pacing and resuming

- Decided before Experiment C runs: after C, a second judge from a different developer (Qwen3 32B, run locally with Ollama) re-judges run 1 of C with the same prompt, criteria and runs. Agreement (kappa per criterion, accept/reject at the chosen thresholds, fault detection) and H3 under the second judge are reported beside the first judge on the same subset. The H3 verdict still rests on the first judge (GLM 5.3 Flash, D1). Added to Chapter 3.
- Requests are paced per provider; interrupted runs of B, C, E and the second judge resume from saved progress; every session is kept in the run folder and in `experiments/RUNS.md`.

## 2026-12-10 — H1 revised before any run

- Decided with the author: full history is the reference for quality, not the practical baseline, since it grows with every turn and stops fitting smaller models. Experiment B now runs at 20, 40 and 80 messages with a fixed 1,500-token budget for the conversational part; recent turns only, filled to the budget, is the baseline.
- H1 in Chapter 3 now reads: at 80 messages, the design is within 5 points of full history (lower bound), at least 15 points above recent turns only, and uses no more than 50% of full history's conversational tokens. Tokens are counted on the conversational part only, because the passages and instructions are identical for every strategy.
- Plan D8 and the Experiment B method in Chapter 10 updated. No experiment has been run.

## 2026-12-10 — Experiment code built; operational details fixed before any run

- Shared code in `experiments/common/` (identifiers with check digits, rule layer, NER runner, knowledge base and deterministic gate, judge, model client with cache and budget guard, manifests, statistics), the data generator, and a runner and analysis script for each experiment, all tested offline with an offline stand-in for the models.
- Fictional insurer: Northwind Insurance, *Everyday Health* plan, 20 articles and 26 named facts (`experiments/data/knowledge.yaml`); 30 question topics across the three tiers (`topics.yaml`); eight Experiment B scenarios (`b-facts.yaml`).
- Decisions D7–D10 recorded in the plan. D7 clarifies how H2 is read for health details: Table 5.1 keeps conditions and treatments in place, so they are scored as over-redaction, not as missed identifiers. Added to Chapter 3.
- H1's token criterion raised with the author (resolved in the next entry).
- No experiment has been run; no model has been called.

## 2026-12-10 — Decisions fixed before any experiment

- Ground truth for Experiment C fixed in Chapter 3: one seeded-fault copy of every generated answer (five fault types), plus the author's review of 100 unaltered answers; coverage on unaltered answers, risk on the equal mix, reported as risk under a stress mix. H3 pass criteria unchanged.
- D2: generator is `deepseek-flash`, same as the answer model. D3: NER candidates newmean-pii-small and Rampart. D5: Experiment D measured first on desktop CPU and WebAssembly as indicative; phones later. D6: non-retention test against the concierge of CareVoiceOS Next running locally.
- Data retention by model providers (ZDR) is out of scope for the experiments: an architecture choice for a real deployment, not an experimental variable. Default provider routing is used.
- No experiment has been run.

## 2026-12-10 — Judge model chosen

- Decided (D1): the judge is `z-ai/glm-5.3-flash` (Z.ai GLM 5.3 Flash) through OpenRouter. The answer and generator models are `deepseek-flash` through DeepSeek directly. Judge and answer model come from different developers, as Chapter 3 requires.
- To check before the first run: whether a zero-data-retention endpoint serves the judge model. If not, OpenRouter requests use `data_collection: "deny"` without `zdr`; the data is synthetic.

## 2026-12-10 — Experiment plan

- Plan for the experiments in `docs/experiments-plan.md`: model access through DeepSeek directly (`deepseek-flash`) and OpenRouter (restricted to providers that keep no data), keys in `.env.local`; synthetic data in two layers so that identifier labels are exact; code layout; order of work.
- Open decisions listed there (D1–D6): judge model, generator model, NER candidates, ground truth for Experiment C, device harness, non-retention test on the product. No experiment has been run.

## 2026-12-09 — When a tier cannot meet its risk limit

- Decided: the assistant goes on answering. If no threshold brings a tier (most likely Tier 3) within its limit, the tier runs at its strictest threshold, the measured residual risk is reported, and the owner of the limit records a decision to accept it. A per-tier switch that turns generative answers off is provided as the cautious, recommended setting for a low risk appetite, but it is not the default. Running above a limit without measuring and accepting the gap is not permitted.
- The pass criteria for H3 are unchanged: if a tier misses its illustrative limit in Experiment C, H3 is reported as partly supported.

## 2026-12-09 — Score for Experiment C fixed in advance

- Decided, before any experiment has run: the judge is a different model from the answering model; five yes/no criteria (grounded, complete enough, responsive, in scope, right action); three judge runs per answer; score = share of the fifteen verdicts that are yes; for Tier 3, grounded, complete enough and in scope are critical (one no rejects); deterministic checks are a gate outside the score; a rejected Tier 3 answer is not regenerated.
- Added to Chapter 3 (*Success criteria*) as an addition to the pre-registered text. The pass criteria for H3 are unchanged.

## 2026-12-09 — R2: see and erase

- Decided: by principle the customer can **see** and **erase** what the assistant remembers. Correcting an item in place is an optional feature, not a requirement. R2 reworded; Chapters 3, 4 and 6 aligned. The sealed session context is treated as a working copy of the chat the customer can read, erased with it.

## 2026-12-09 — Language support is out of scope

- Decided: the thesis is about the redaction approach and its logic, not language coverage. Language support is out of scope and the experiments are run in English.
- Change to the pre-registered text, made before any experiment has run: in the success criteria for H2, the *Also reported* column read "English and Traditional Chinese separately" and now reads "Precision, recall and F1 per entity type" only. Reason: language support is out of scope. The pass criteria for H2 are unchanged.

## 2026-12-09 — Two contexts; the thesis as reference design

- Decided: the thesis is the reference design (north star) and CareVoiceOS Next is its first implementation. Where they differ, the thesis states the target and Chapter 4 reports the product's status.
- Decided: two contexts. The *customer edge context* (conversation and what is derived from it) lives on the device and is the subject of the thesis. The *customer services context* (data the services generate and keep, and context built from it) lives on the backend under existing data governance; it is part of the design but outside the experiments.
- Chapter 3: data table regrouped by context with one new row; R1 reworded to name the edge context; R10 added for the services context. The hypotheses and the success criteria tagged `v0.2-preregistration` are unchanged.
- Chapter 4: principle P8 (two contexts, one explicit bridge); services-context component; Figures 4.1 and 4.2 updated.

## 2026-12-09 — Success criteria set before any experiment

- Chapter 3 reviewed and reworded by the author, including T5 (tool use versus the data boundary) and requirement R9.
- Success criteria for H1, H2, H2b, H3 and H4 added to Chapter 3 (*Success criteria*) and to each experiment's README. No experiment has been run. These criteria may only change before the experiment that tests them, in a dated commit with a reason.
- Tool use is a separate Experiment E. Chapters 4–14 outlines aligned with Chapters 1–3.

## 2026-12-07 — Abstract written

- Abstract rewritten in the author's own words, replacing the AI-assisted draft. It frames the problem through enterprise GenAI adoption and ROI, places CareVoiceOS Next as the case, and describes layered PII redaction on the device and along the server-side flow.
- Its text moved out of the guide block so it appears in the final PDF; the guide checklist and title options stay as working notes.
- Open: the last sentence states results; revisit once Chapter 10 has data.
- Build: BasicTeX with a minimal package list replaces MacTeX in the setup instructions.

## 2026-12-07 — Case study may name CareVoice

- The CareVoice Limited has given permission to name the company and its products **CareVoiceOS Next** and **PATH** in this thesis. The case study (Chapter 9) uses them as the primary case.
- Scope of the permission: names and a description of the architecture. Internal identifiers, client or customer data and unreleased plans stay out.
- Author: Fan Di (Shane), Independent Researcher; reviewer guide and acknowledgements added; author LinkedIn linked.

## 2026-12-07 — Repository set up (`v0.1-outline`)

- Chapter skeleton created from the thesis framework: 14 numbered chapters, abstract, references, two appendices (deliverables checklist, tools).
- Numbering: the framework's §2 *Introduction* is Chapter 1 here (the abstract is unnumbered), so framework §n = Chapter n−1.
- Draft abstract added inside a guide block, marked for rewriting in the author's own voice.
- Title chosen for now: *Governing AI Chat in Regulated Environments: Edge-First Memory, Privacy Boundaries and Deterministic Safety for Insurance, Finance and Healthcare*.
- Build tooling: Pandoc + XeLaTeX, draft/final modes, progress table, public-safety lint, CI releases.
