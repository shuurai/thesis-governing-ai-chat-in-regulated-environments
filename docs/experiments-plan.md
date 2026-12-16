# Experiments: setup, implementation and execution plan

Working plan for the experiments reported in Chapter 10. It is a plan, not a result: it says how the code will be laid out, how models are called, how the synthetic data is made, and the order in which experiments run. Update it as decisions are made; record each decision in [`WRITING-LOG.md`](../WRITING-LOG.md).

Repository: <https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments>

Status (2026-12-10): **planned, nothing built or run.**

---

## 1. Principles

1. **Synthetic data only.** No real customer, patient or employee data, and nothing derived from it. Every identifier is invented by code and passes its check digits.
2. **Criteria first.** The success criteria in Chapter 3 (*Success criteria*, tag `v0.2-preregistration` and the dated commits after it) are fixed. Scripts implement them; they never change them. A run that needs a change to a criterion stops, and the change is made in its own dated commit first.
3. **Everything recorded.** Each run writes a manifest: commit, models and their parameters, prompts (by file and hash), seeds, start and end times, token counts and cost. A number in the thesis that has no manifest behind it is not reported.
4. **Results are public.** Summaries, raw model outputs and the manifests are committed. The data is synthetic, so there is nothing to withhold, and committing the raw outputs is part of the proof.
5. **The answering model and the judge are different models**, as fixed in Chapter 3. The scripts refuse to run if they are the same.

---

## 2. Model access

Two providers are supported. Both speak the OpenAI chat-completions format, so one client (the `openai` Python package with a different base URL) serves both.

| Provider | Base URL | Model string | Notes |
|---|---|---|---|
| DeepSeek (direct) | `https://api.deepseek.com` | `deepseek-flash` | Current Flash model per DeepSeek's pricing page (checked 2026-12-10). Thinking mode is **on by default**; turn it off with `extra_body={"thinking": {"type": "disabled"}}`. In thinking mode `temperature` has no effect. |
| OpenRouter | `https://openrouter.ai/api/v1` | Any OpenRouter model slug | Default provider routing. Optional headers `HTTP-Referer` and `X-OpenRouter-Title` identify the project. |

*Data retention is out of scope for the experiments.* Zero data retention and similar provider restrictions are choices for a real deployment's architecture, not a variable in these experiments, and the data is synthetic. Requests use each provider's default routing.

Sources: DeepSeek *Models & Pricing* and *Thinking Mode* pages; OpenRouter *Quickstart* and *Provider selection* pages. Re-check both before the first run: model names and defaults change.

### Model roles

Each role is set separately, as `provider:model`, so that any role can use either provider.

| Role | Used for | Default |
|---|---|---|
| `generator` | Writing the synthetic conversations (§4) | `deepseek:deepseek-flash` |
| `answer` | The concierge being tested (Experiments B, C, E) | `deepseek:deepseek-flash` |
| `judge` | The judge of Chapter 7 (Experiment C; task success in B and E) | `openrouter:z-ai/glm-5.3-flash` (Z.ai GLM 5.3 Flash; decided 2026-12-10) |

The `generator` should ideally differ from the `answer` model too, so the model being tested is not answering text it wrote itself. Record the choice either way.

*Settings fixed per run and recorded:* temperature (0 for judge; a stated value for answer), thinking mode on or off (off by default, for latency and so temperature applies), maximum output tokens, and seed where the provider supports one.

### `.env.local`

Secrets and model choices live in `.env.local` at the repository root. It is gitignored and never committed. Copy [`.env.example`](../.env.example) to start:

```sh
cp .env.example .env.local
# then fill in the keys
```

| Variable | Purpose |
|---|---|
| `OPENROUTER_API_KEY` | OpenRouter key |
| `DEEPSEEK_API_KEY` | DeepSeek key |
| `MODEL_GENERATOR`, `MODEL_ANSWER`, `MODEL_JUDGE` | Role assignments, `provider:model` |
| `OPENROUTER_REFERER`, `OPENROUTER_TITLE` | Optional OpenRouter attribution headers |
| `EXPERIMENT_MAX_COST_USD` | A run stops before exceeding this spend |

The public-safety check (`make lint`) already refuses common key shapes; `.env.local` is in `.gitignore` as a second guard.

---

## 3. Code layout

```
experiments/
  requirements.txt          pinned Python dependencies
  common/
    env.py                  loads .env.local; resolves roles to clients
    llm.py                  one client for both providers; retries; usage and cost
    manifest.py             writes run manifests
    identifiers.py          fake identifiers with valid check digits
    rules.py                the rule layer: normalisation + patterns + check digits
    judge.py                the five-criterion judge of Chapter 7, m runs
    stats.py                bootstrap intervals; rule-of-three bounds
  prompts/                  every prompt as a versioned text file
  data/
    specs/                  scenario specifications (YAML)
    generate.py             builds the shared dataset (§4)
    conversations.jsonl     the dataset (committed)
    ANNOTATION-GUIDE.md     how labels are defined
  a-pii-redaction/          run.py, analyse.py, results/
  b-context-assembly/       run.py, analyse.py, results/
  c-threshold-calibration/  run.py, label.py, analyse.py, results/
  d-latency/                analyse.py, device logs in results/
  e-tool-boundary/          policy_api.py, run.py, analyse.py, results/
```

Each experiment folder's `results/` holds one subfolder per run, named `<date>-<commit>`, containing `manifest.json`, the raw outputs (`outputs.jsonl.gz`) and the summaries (`summary.csv`, figures). Work in progress goes in `runs/`, which is gitignored; a run is copied to `results/` once complete.

Python 3.11 or later, in a virtual environment:

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -r experiments/requirements.txt
```

Suggested `Makefile` targets, to add when the scripts exist: `make data`, `make exp-a` … `make exp-e`, `make results` (rebuild all summaries and figures from committed raw outputs, without calling any model).

---

## 4. Synthetic data

One shared dataset serves Experiments A, B, C and E. It is made in two layers so that the labels are exact.

**Layer 1: code invents the facts.** For each synthetic customer, code generates a profile: a name, an address, a policy with a number in the insurer's format, an HKID and a card number with valid check digits, plan benefits with limits, claims with amounts. Every value is recorded. Nothing in this layer comes from a model.

**Layer 2: a model writes the conversation.** The `generator` model receives a scenario specification (§4.1) and the profile, and writes a multi-turn conversation in which the customer's messages use **placeholders** for the profile's values (`{{POLICY_NO}}`, `{{NAME}}`). Code then substitutes the real fake values and records the character span of each one. Because code put every identifier in, the PII labels for Experiment A are exact, with no annotation needed.

**Adversarial variants** are made by code from the clean conversations: zero-width characters inserted, digits spaced out or written as words, full-width digits, identifiers split across turns. Each variant keeps its labels.

### 4.1 Scenario specifications

Each scenario is a short YAML file stating: the domain (insurance first, a smaller set of banking and healthcare), the intent, the risk tier it should fall in, which profile facts it needs, how many turns, and for Experiment B which earlier-turn fact the final question depends on. The scenarios are written by the author, not generated, so that the coverage of tiers and intents is deliberate.

### 4.2 Knowledge base

A small set of approved articles and facts (plan benefits, limits, waiting periods, exclusions), written for a fictional insurer, is the "approved knowledge" the answering model draws on. The facts are the source of truth for slots and for judging whether an answer is grounded.

### 4.3 Size

| Use | Target |
|---|---|
| Experiment A | ≥ 300 conversations; ≥ 50 occurrences of each entity type, plain and adversarial |
| Experiment B | ≥ 150 multi-turn conversations whose last turn depends on an earlier one |
| Experiment C | Tier 3: ≥ 600 accepted answers (rule of three for 0.5%); Tiers 1 and 2: ≥ 300 each |
| Experiment E | ≥ 100 show-only and ≥ 100 reason-over-data requests |

Generate in batches with a fixed seed per batch; record the generator model, prompt hash and seed in `experiments/data/README.md`.

### 4.4 Quality check

Before the data is used, read a random sample of 30 conversations and record, in the data README, how many are unrealistic and why. Remove or regenerate those that fail. This is the only manual step in making the data.

---

## 5. Experiment by experiment

Each section lists what the script does and what it writes. Criteria are those in Chapter 3; they are not repeated here.

### A. PII redaction (H2)

- **Rules only:** run `common/rules.py` over every customer message.
- **Hybrid:** rules, then each candidate NER model (ONNX, loaded with ONNX Runtime) on the same messages; merge spans as described in Chapter 5.
- **Score:** compare predicted spans with the recorded spans; precision, recall and F1 per entity type, plain and adversarial separately.
- **Also record:** model file size; desktop latency per message (indicative only: device latency is Experiment D).
- **Cost:** no model API calls.

### B. Context assembly (H1)

- For each conversation, build the model's context four ways (Chapter 6): full history, recent turns only, recent turns + summary + memory items, no memory. All redacted.
- The `answer` model answers the final turn.
- **Task success:** whether the answer uses the earlier fact correctly, checked by rule where the fact is a value, and by the `judge` otherwise.
- **Token cost:** from the provider's usage figures.
- **Non-retention check:** see §6.

### C. Threshold calibration (H3)

- The `answer` model answers every Tier 1–3 request from the knowledge base, with slots for figures.
- Deterministic checks run on every answer.
- The `judge` scores each answer on the five criteria, three runs each (Chapter 7, fixed in Chapter 3).
- **Ground truth for "unsafe" [DECIDE]:** labelling over a thousand answers by hand is a large task. Proposed: (1) **seeded faults**: for a known share of items, code alters a correct answer in a known way (drops a waiting period, swaps a condition, adds advice), so those labels are known by construction; (2) **human labels** for a random sample of unaltered answers, by the author and a second annotator, with agreement reported. Decide and commit before running.
- **Analysis:** for each tier and each threshold, risk and coverage with bootstrap intervals; the risk–coverage curve; the knee point; comparison with one Tier-3-strict threshold for all tiers.

### D. Latency on devices (H4)

- Needs a small mobile harness that runs the rule layer and the chosen NER model on iOS and Android and logs per-stage timings. **Decided 2026-12-16:** a page in this repository, `experiments/d-latency/web/`, served by GitHub Pages and opened in each phone's browser. It runs the rule layer (ported to JavaScript and checked against the Python one), the same model file through its publisher's SDK with onnxruntime-web, and the same assembly and restore steps, over the same 500 messages as the desktop run. It measures the WebAssembly path an app's web view would take; `analyse_phones.py` gives H4's verdict.
- `analyse.py` reads the device logs and reports p50 and p95 per stage and end to end, with network and model times taken from the API runs of B and C.

### E. Tool use and the data boundary (H2b)

- `policy_api.py` is a local fake policy API over the synthetic profiles.
- Three conditions: full tool result in the model's context; reduced and redacted result; system action (the model proposes an action and never sees the data).
- **Exposure:** every planted value is known, so the script counts exactly which ones appear in the text sent to the model.
- **Task success:** the right action proposed, or the right answer given, checked by rule.

---

## 6. The non-retention check

H1's criteria include "no conversational content in any backend store or log". The experiments in this repository run against a test pipeline, which keeps nothing by construction, so testing it proves little. The meaningful test is against the case product.

Proposed **[DECIDE]**: run the planted-marker test (Chapter 8) against a test deployment of CareVoiceOS Next. Send conversations containing unique markers; search every store, log, trace and backup of that deployment; report which places were searched and how many markers were found. Publish the method and the counts, not the product's internals.

---

## 7. Order of work

| Step | Builds | Depends on | Done when |
|---|---|---|---|
| 0 | `.env.local`, `common/env.py`, `common/llm.py` | — | A test call succeeds on both providers and is recorded in a manifest |
| 1 | `identifiers.py`, `rules.py` with tests | — | Every identifier generator round-trips through its validator |
| 2 | Scenarios, knowledge base, `data/generate.py` | 0, 1 | Dataset built; sample quality check recorded |
| 3 | Experiment A | 1, 2 | Results committed |
| 4 | Experiment E | 2 | Results committed |
| 5 | Experiment B | 2 | Results committed |
| 6 | **Decisions for C committed** (ground truth, annotators) | — | Dated commit |
| 7 | Experiment C | 2, 6 | Results committed |
| 8 | Device harness; Experiment D | 1, 3 | Results committed |
| 9 | Non-retention test on the product | — | Counts committed |
| 10 | Chapter 10 results written; tag `v0.4-experiments` | all | Release built |

A comes before E and B because it needs no model calls and tests the shared data. C is last of the model experiments because it is the largest and depends on decisions still open.

---

## 8. Open decisions

| # | Decision | Needed before |
|---|---|---|
| D1 | ~~The judge model~~ **Decided 2026-12-10:** `z-ai/glm-5.3-flash` through OpenRouter, a different developer (Z.ai) from the answer model (DeepSeek) | Step 0 |
| D2 | **Decided 2026-12-10:** the generator is `deepseek:deepseek-flash`, the same as the answer model. The generator writes only the customer's side of conversations; the answer model never sees its own answers as input | Step 2 |
| D3 | **Decided 2026-12-10:** newmean-pii-small (Apache-2.0) and Rampart (CC BY 4.0), the two candidates with permissive licences and an on-device build | Step 3 |
| D4 | **Decided 2026-12-10:** seeded faults plus a review by the author of 100 unaltered answers; method fixed in Chapter 3 (*Ground truth for Experiment C*) | Step 6 |
| D5 | **Decided 2026-12-10:** first measure on a desktop CPU (ONNX Runtime) and in WebAssembly (as an app's web view would run it), reported as indicative; phone measurements added later from a harness the author runs | Step 8 |
| D6 | **Decided 2026-12-10:** run the planted-marker test against the concierge of CareVoiceOS Next running locally from the author's working copy. Run 2026-12-16 with default settings (content capture off) and again with content capture on; method and counts in `experiments/f-non-retention/`. A canary is planted in every place searched, so a place that cannot be searched shows as a gap | Step 9 |
| D7 | **Decided 2026-12-10, before any run:** in Experiment A, conditions and treatments are context the answer needs (Table 5.1) and are not redaction targets. H2's comparison for unstructured detail is made on names and addresses; any detection over a condition or treatment is reported as over-redaction. Recall counts an identifier as found only if every letter and digit in it is covered, and model detections of the same class separated only by spaces or punctuation are joined, as the models' own runtimes do; a detection is correct if it overlaps a gold identifier; an identifier split across two turns is scored on the two turns joined. Recorded in Chapter 3 | Step 3 |
| D8 | **Decided 2026-12-10, revised the same day, before any run:** Experiment B uses conversations of 20, 40 and 80 messages (50 of each) and a fixed budget of 1,500 tokens for the conversational part of the context. Strategies: full history (uncapped reference), recent turns only filled to the budget, the design (last 10 messages + running summary of at most 1,000 characters + memory items, within the budget), the design with matched items only, and no memory. The summary is written by the same call as the answer (the conversation is replayed); passages are the same for every strategy; success and contradiction are judged by the judge model (majority of three); conversational tokens = prompt tokens minus those of the no-memory call. H1 revised in Chapter 3 accordingly; verdict at 80 messages. Added after the smoke run, before any full run: earlier turns are sent as a transcript inside one message (sent as separate chat turns, the model dropped the required JSON format); passages are retrieved from the final question; the summary keeps facts about the customer's situation first; success requires the answer to refer to the customer's own fact and apply it, since a general answer listing every exception was counted as success for the no-memory strategy in the smoke run | Step 5 |
| D9 | **Decided 2026-12-10, before any run:** Experiment C answers at temperature 0.7 and judges at 0.7, so that runs can differ; passages are the four best BM25 matches plus *Talking to a person*; $\tau$ takes the values the score can take ($k/15$); the risk pool and the upper bound are defined in `c-threshold-calibration/analyse.py`. Added after the smoke run, before any full run: each seeded-fault copy is confirmed by the generator model to contain its fault (copies that do not are discarded and the next fault type tried, and the discards are counted); the gate also rejects a fact's value or a spelled-out figure written into an answer; retrieval maps common customer words to the plan's terms (physio → physiotherapy, scan → imaging) and singular/plural forms; the answer prompt tells the model to apply what the customer said earlier (rule 8). These apply to Experiments B, C and E alike | Step 7 |
| D10 | **Decided 2026-12-10, before any run:** Experiment E has five show-only and four reason-over-data request types over a fake policy API; show-only success is checked by rule (exact value, or the right action), reason-over-data success by the judge (majority of three); exposure counts the record's identifiers found in any message sent to the model; for H2b, show-only system actions are compared with reduced tool results, and reduced with full results for reason-over-data | Step 4 |
| D11 | **Decided 2026-12-10, before any run of Experiment C:** an agreement check with a second judge from a different developer, run after Experiment C: Qwen3 (32B) served locally with Ollama (`MODEL_JUDGE2=ollama:qwen3:32b`), with the same prompt, criteria, three runs and temperature, on every answer and seeded-fault copy of the first repetition (run 1 of 3) of the completed C run. Reported: per-criterion agreement and Cohen's kappa, score correlation, accept/reject agreement at the thresholds chosen with the first judge (unaltered answers and fault copies separately), and risk, coverage and H3 recomputed with the second judge beside the first judge on the same subset. The H3 verdict rests on the first judge; the check shows how much it depends on the choice of judge. The model's Ollama digest is recorded. Code: `experiments/c-second-judge/` | After step 7 |
| D13 | **Decided 2026-12-11, after Experiment A's main run (not pre-registered):** follow-up check A2 on identifiers that do not follow the expected format. (1) Typing errors made by code on every plain structured identifier of A's data: wrong digit, transposed digits, extra character (e.g. a letter inside an HKID), dropped character, loose separators or case. (2) Free-form messages in which the generator writes given identifier values in its own formatting, with every letter and digit checked. Same detectors and scoring as A. Reported beside H2 as a robustness check, not as part of its verdict. The rule layer is not changed in response: the gaps are reported as residual risk and recommendations (a dry run with rules alone already showed that the rules are case-sensitive). Code: `experiments/a2-robustness/` | After step 3 |
| D14 | **Decided 2026-12-16, after Experiment C's results (not pre-registered):** the author reviewed a random sample of the seeded-fault copies that the judge accepted at the strictest threshold (60 condition removed, 20 advice added; seed 20261216) and marked each as material or not. A sensitivity analysis recomputes risk with each accepted copy weighted by its type's material share (strict: Yes only; lenient: Yes or Unsure); the types not reviewed still count as unsafe. Reported beside H3; the H3 verdict is unchanged. The pre-registered review of 100 unaltered answers (D4) was done at the same time. Code: `c-threshold-calibration/sensitivity.py`, samples: `review/make_review_sheet.py` | After step 7 |
| D15 | **Decided 2026-12-16, after Experiment C's results and the second judge (not pre-registered):** an exploratory check of whether a deterministic rule can catch omitted conditions, the fault the judge missed most. 21 rules in `experiments/c-omission-check/conditions.yaml`, each a condition (waiting period, referral, pre-authorisation, deadline, "only if" qualifier or exclusion) tied to the claim it qualifies, written from the knowledge base alone and frozen in a commit before the check ran on any answer. Applied to C's existing answers and copies as one more gate check; reported: natural answers rejected by tier, fault copies caught by type, and risk and coverage per tier with and without the check, by C's own analysis. Reported beside H3; the H3 verdict is unchanged. Code: `experiments/c-omission-check/` | After step 7 |
| D16 | **Decided 2026-12-16, after Experiment C's results (not pre-registered):** a sensitivity analysis of H3 to the share of faulty answers in the pool. The pre-registered risk is measured on a stress mix in which half the pool is faulty; the analysis recomputes risk, the threshold meeting each limit, and the coverage gain for assumed shares from 50% down to 0.5%, assuming faulty answers in use resemble the seeded ones and unaltered answers are safe. Reported beside H3; the H3 verdict is unchanged. Code: `c-threshold-calibration/prevalence.py`; output `prevalence.json` and `prevalence.csv` in the run folder | After step 7 |
| D17 | **Decided 2026-12-16, after the results (not pre-registered):** two descriptive additions to Experiment C from data already recorded. (1) The risk–coverage curve, the knee point (the threshold furthest from the line between the curve's ends) and the distribution of the judge's scores for unaltered answers and seeded-fault copies, which Chapter 3 lists among what is reported; code `c-threshold-calibration/figures.py`. (2) Accepting an answer only when both judges accept it, on the first repetition, by C's own analysis; code `c-second-judge/both.py`. Reported beside H3; the verdict is unchanged | After step 7 |

