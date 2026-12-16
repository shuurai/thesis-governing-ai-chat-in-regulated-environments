# Experimental Design and Evaluation {#sec:experiments}

This chapter reports five experiments, one for each hypothesis stated in Section \ref{sec:rq}, as mapped in Table \ref{tbl:exp-map}. It starts with what they share, i.e. the repository, the models, the synthetic data and the rules fixed before any of them ran (Section \ref{sec:exp-setup}), then describes each experiment and its results (Sections \ref{sec:exp-a} to \ref{sec:exp-e}), and brings the results together in Section \ref{sec:exp-summary}.

| Experiment | Hypothesis | Research question | Requirements |
|---|---|---|---|
| A: PII redaction | H2 | RQ2 | R3 |
| B: Context assembly | H1 | RQ1 | R1, R4 |
| C: Threshold calibration | H3 | RQ3 | R5 |
| D: Latency on devices | H4 | RQ4 | R7 |
| E: Tool use and the data boundary | H2b | RQ2 | R9 |

Table: Experiments, hypotheses, research questions and requirements \label{tbl:exp-map}

## Setup and reproducibility {#sec:exp-setup}

*The repository.* All code, data, prompts and results are public, in the repository of this thesis at <https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments>. The experiments live under [`experiments/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/v1.0-preview.2/experiments), one folder per experiment, and the plan they follow is in [`docs/experiments-plan.md`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/blob/v1.0-preview.2/docs/experiments-plan.md).

*Fixed in advance.* The success criteria for every hypothesis, the definition of the judge's score, and the procedure (three runs per condition, bootstrap confidence intervals) were committed before any experiment ran (Section \ref{sec:rq-criteria}; tag `v0.2-preregistration` and the dated commits after it). The commit history shows the order. Any change made before an experiment ran is recorded with its reason, and no criterion was changed after an experiment ran. Analyses added after the results (decisions D13 to D17) are labeled as such where they are reported.

*Models.* Models were reached through two providers, both of which accept the same request format: DeepSeek directly [@deepseek-api], using its Flash model, and OpenRouter [@openrouter-docs], which gives access to models from other developers. Each provider's default routing was used, as data retention by model providers is a choice for a real deployment rather than a variable of these experiments, and all data is synthetic. 

Three roles were assigned separately, with a second judge added for Experiment C (Table \ref{tbl:exp-models}).

| Role | Purpose | Model |
|---|---|---|
| Generator | Writes the customers' side of the synthetic conversations | DeepSeek Flash (`deepseek-flash`), through DeepSeek |
| Answer | The assistant under test | DeepSeek Flash (`deepseek-flash`), through DeepSeek |
| Judge | Scores answers (Section \ref{sec:og-score}) | GLM 5.3 Flash (`z-ai/glm-5.3-flash`) from Z.ai, through OpenRouter; a different developer from the answer model |
| Second judge | Scores Experiment C's first repetition again (Section \ref{sec:exp-c}) | Qwen3 32B (`qwen3:32b`, 4-bit quantized), run locally with Ollama |

Table: Model roles in the experiments \label{tbl:exp-models}

The exact model versions, settings and dates are recorded in each run's manifest.

*Records of each run.* Every run writes a manifest with the commit it ran from, the models and their settings, the prompts used, the random seeds, timings, token counts and cost. Raw model outputs and the summaries derived from them are committed alongside, in a `results/` folder in each experiment's directory. Every figure and table in this chapter can be rebuilt from those files without calling a model again.

## The synthetic dataset {#sec:exp-data}

All experiments use synthetic data, as real conversations are not kept (R1), and could not be used for research even if they were.

The dataset is made in two layers, so that its labels are exact. First, code invents a set of fictional customers: names, addresses, policies, identity numbers and card numbers, each identifier passing its check digits, and plan benefits, limits and claims. Then the generator model writes multi-turn conversations from scenario descriptions written by the author, using placeholders where a customer would mention a personal detail. Code fills each placeholder with the invented value and records where in the text it was placed. Because code inserted every identifier, the location and type of each one is known without manual annotation.

Adversarial variants are produced by code from the clean conversations: invisible characters inserted, digits spaced out or written in words, full-width digits, identifiers split across turns.

A small knowledge base for a fictional insurer, with articles and named facts such as limits and waiting periods, serves as the approved knowledge the answering model drew on.

The dataset, the scenario descriptions, the generator prompts and the knowledge base are in [`experiments/data/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/v1.0-preview.2/experiments/data).

*Size and quality.* The dataset was generated once, with seed 20261210, and checked by script and by reading before any experiment ran ([`experiments/data/QUALITY.md`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/v1.0-preview.2/experiments/data/QUALITY.md)). It has four parts, listed in Table \ref{tbl:exp-data}.

| Part | Used by | Size |
|---|---|---|
| Conversations with recorded identifiers | A | 400 conversations, 822 customer turns; 98 adversarial variants |
| Requests by tier, with fictional customer profiles | C, E | 1,498 requests (Tier 1: 500, Tier 2: 300, Tier 3: 698); 400 profiles |
| Long conversations ending with a question about an earlier fact | B | 150 conversations, 50 each of 20, 40 and 80 messages; the fact is in a memory item in 51 and in the conversation in 99 |
| Knowledge base of a fictional insurer | B, C, E | 20 articles with named facts |

Table: Parts of the synthetic dataset \label{tbl:exp-data}

The identifiers recorded in Experiment A's conversations are: names 344, other people's names 78, phone numbers 163, policy numbers 169, email addresses 116, claim numbers 107, addresses 105, card numbers 90, dates of birth 84, Hong Kong identity numbers 70 and IBANs 49; and, as context that is not redacted, conditions 122 and treatments 147. The adversarial variants split an identifier across turns (38), space out its characters (21), use full-width digits (16) or zero-width characters (16), or spell it out (7). IBAN has one instance fewer than the 50 per type planned; it is reported as is. The check found four conversations in B in which the fact was stated later than planned, still outside the recent window, and corrected their recorded position; it changed nothing else.

## Experiment A: PII redaction effectiveness {#sec:exp-a}

*Hypothesis and criteria.* H2, with the criteria of Section \ref{sec:rq-criteria}.

*Method.* Every customer message in the dataset is passed through two detectors. The first is the rule layer alone: normalization, patterns and check digits (Section \ref{sec:pii-pipeline}). The second is the rule layer followed by a small NER model, with the two sets of detections merged. Each detection is compared with the recorded location of the identifiers, and precision, recall and F1 are computed for each entity type, separately for clean and adversarial text. The candidate models are listed in Table \ref{tbl:pii-models}; each is run in its published on-device form. Model size is recorded. Latency measured here, on a desktop machine, is indicative only; latency on phones is Experiment D.

*Materials.* Code and results: [`experiments/a-pii-redaction/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/v1.0-preview.2/experiments/a-pii-redaction).

*Models.* Two small on-device NER models were tested, each in its published quantized ONNX form: `newmean-pii-small` (7.1 MB) and Rampart (14.7 MB). Each was run alone and after the rule layer (hybrid). Scoring follows Section \ref{sec:rq-criteria} and decision D7 of the plan: an identifier counts as found only if every letter and digit of it is covered, and a detection over a condition or treatment is over-redaction.

*Results.* Table \ref{tbl:exp-a} gives recall, with 95% bootstrap intervals where they are not degenerate.

| Identifiers | Cases | Rules | Hybrid, newmean | Hybrid, Rampart |
|---|---|---|---|---|
| With check digits | plain (313) | 100 | 100 | 100 |
| With check digits | adversarial (53) | 100 | 100 | 100 |
| Other structured | plain (437) | 100 | 100 | 100 |
| Other structured | adversarial (26) | 100 | 100 | 100 |
| Names | plain (422) | 0 | 96.0 [94.1, 97.9] | 82.2 [78.4, 86.0] |
| Addresses | plain (105) | 0 | 98.1 [95.2, 100] | 32.4 [23.8, 41.0] |

Table: Experiment A: recall (%) by kind of identifier \label{tbl:exp-a}

Precision on structured identifiers was 100% for the rules and for both hybrids (about 830 detections each), so the hybrid lost nothing there. Precision of the hybrid with `newmean` was 97.1% on names and 99.1% on addresses. It removed no condition or treatment; Rampart removed 4.5% of them. Without the rules, the models alone found 95.5% (`newmean`) and 55.6% (Rampart) of plain check-digit identifiers, so it is the rule layer that makes structured identifiers reliable. On a desktop CPU (an Apple M2 Max), the `newmean` model took 13 ms per message at the median and 20 ms at p95.

All criteria of H2 were met with either model: 100% and at least 95% recall on structured identifiers, a gain of 96 points on names and 98 on addresses with `newmean` (82 and 32 with Rampart), and no loss of precision. **H2 is supported.**

*A limit of this result, and a follow-up check.* The identifiers in the dataset were written in the formats the rules were built for, so the rules' 100% only shows that they cover those formats, and says nothing about how they cope with others. A follow-up check, decided after A's results and not part of H2's verdict (decision D13), altered every plain structured identifier by code, and had the generator write 221 messages giving identifier values in its own formatting. With a wrong or transposed digit, the rules alone found only about 40% of identifiers, because the check digit then fails (wrong digit 39.7%, transposed 38.6%), with an extra or dropped character 0.9% and 2.4%, and with loose separators or a change of case 68.4%. The hybrid with `newmean` found 91.1% to 97.1% in each case, the hybrid with Rampart 43.5% to 88.5%. In the free-form messages, recall was 94.8% for the rules, 98.0% for the hybrid with `newmean` and 94.8% with Rampart. The rules are case-sensitive, which was not changed in response, and is reported as residual risk. Materials: [`experiments/a2-robustness/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/v1.0-preview.2/experiments/a2-robustness).


## Experiment B: Context assembly {#sec:exp-b}

*Hypothesis and criteria.* H1, with the criteria of Section \ref{sec:rq-criteria}.

*Method.* Each conversation in this set ends with a question that can only be answered correctly using something said earlier, either early in the same conversation or in a memory item kept from an earlier one. Conversations are 20, 40 or 80 messages long, and the conversational part of the context has a fixed budget of 1,500 tokens. The final question is answered with five contexts: the full history (uncapped, the reference for quality); recent turns only, filled up to the budget; recent turns with the running summary and memory items, the design of Section \ref{sec:memory-context}; the same with only the memory items that match the question; and no memory. The measure is *task success*: the share of final questions answered correctly with the help of the earlier fact. An answer counts as a success only if it refers to the customer's own fact and applies it to the question; a general answer that lists every rule and exception without relating them to this customer does not. The judge model decides this for each answer, and separately marks whether the answer contradicts the earlier fact. Conversational tokens are the providers' prompt tokens for a call minus those of the same call with no conversational context.

*Settings.* Each of the 150 conversations was answered three times with each strategy (temperature 0.7), so each cell has 150 answers. The recent window is 10 messages and the running summary at most 1,000 characters. The judge reads each answer three times, and the majority decides whether it is a success.

*Non-retention.* The second part of H1, that nothing conversational is kept on the backend, was tested with the planted-marker test of Section \ref{sec:audit-regulators}, against the AI Concierge of CareVoiceOS, run locally from the author's working copy with its test harness. Three chats of seven turns were sent as a test customer. Six of the seven turns carried their own random marker, in a name, a detail, an identifier, a statement to remember, a request for a person and a crisis message, while the fifth asked a question answered from earlier turns, so 18 markers were sent in all. Every database, table, key, object, mail, log, raw volume and container file of the deployment, and every file written on the host during the run, was then searched for each marker as text and in hex, base64 and UTF-16. A distinct value planted in each place first showed that the search could find it there. Method and counts: [`experiments/f-non-retention/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/v1.0-preview.2/experiments/f-non-retention).

*Materials.* [`experiments/b-context-assembly/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/v1.0-preview.2/experiments/b-context-assembly).

*Results.* Table \ref{tbl:exp-b} gives task success, as the percentage of the 150 answers in each cell judged a success, and the conversational tokens sent.

| Strategy | 20 messages | 40 messages | 80 messages | Tokens at 80 |
|---|---|---|---|---|
| Full history (reference) | 30.0 [23.3, 37.3] | 38.0 [30.0, 45.3] | 50.0 [42.7, 58.0] | 2,652 |
| Recent turns only | 34.0 [26.7, 41.3] | 19.3 [13.3, 26.0] | 2.7 [0.7, 6.0] | 1,220 |
| Design: recent + summary + memory items | 52.0 [44.0, 60.0] | 51.3 [43.3, 58.7] | 58.7 [50.7, 66.7] | 570 |
| Design, matched items only | 53.3 [45.3, 61.3] | 44.0 [36.0, 52.0] | 48.0 [40.7, 56.0] | 540 |
| No memory | 4.0 [1.3, 7.3] | 3.3 [0.7, 6.7] | 3.3 [0.7, 6.7] | 0 |

Table: Experiment B: task success (%) by context strategy and conversation length, and conversational tokens \label{tbl:exp-b}

At 80 messages, the design scored 8.7 points above full history (paired interval 0.0 to 18.0) and 56.0 above recent turns only (48.0 to 64.0), with 21.5% of full history's conversational tokens. No answer contradicted the earlier fact under any strategy. In the planted-marker test, with the product's default settings, none of the 18 markers was found in any place searched, including the traces of the 35 model calls made during the chats; the statements saved to long-term memory were not found as text anywhere. All criteria of H1 were met. **H1 is supported.**

However, the result needs to be qualified in three ways. Firstly, the design's lead over full history comes from the questions whose fact was kept in a memory item from an earlier conversation, which full history does not contain (66.7% against 3.3% at 80 messages, 30 answers). On questions about an early turn of the same conversation, the design scored 56.7% and full history 61.7%, a difference of −5.0 points (−14.2 to +5.0), so on those alone the design would not show that it is within 5 points of full history. Secondly, sending only the memory items that match the question did worse than sending all of them at 80 messages (−10.7 points, −20.0 to −1.3), as matching by words lost facts the answer needed. Finally, the same strategy differed by up to 12 points between the three runs, so differences of a few points between strategies are within noise.

The non-retention test was also run with content capture switched on, a setting that only the Data Compliance Officer (a special data role in CareVoiceOS's governance features) can change and that keeps prompts and outputs of model calls in the trace store for 1 to 30 days. Markers were then found in the trace store and in its raw upload files, and nowhere else. Every one was in the output of a model call, and none in its input, as the customer's message, earlier turns, the summary and memories were captured as a placeholder, as designed, but answers repeating a name the customer gave and statements extracted for memory were captured as written. Masking what the customer wrote on its way into a model call is therefore not enough when the output of that call is kept, because the output can repeat it. Section \ref{sec:exp-summary} returns to this finding.

The test also confirmed one part of the design working as intended, while showing a weakness in it. Each turn record keeps a shortened hash of the question and of the answer in place of their text, so that a customer who still has the conversation can later show what was said. All 42 hashes of the questions and answers sent during the test were found in the turn records, as designed. However, the hash is computed from the text alone, without a secret key, so anyone able to read the records could test a guess at what a customer wrote, by hashing the guessed message and checking whether the result appears. For long, personal messages a guess is unlikely to succeed, but short and predictable ones, such as a common question or a fixed reply, are easy to guess. Computing the hash with a key held by the organization would keep its purpose and close this gap.

## Experiment C: Threshold calibration {#sec:exp-c}

*Hypothesis and criteria.* H3, with the criteria and the score definition of Section \ref{sec:rq-criteria}.

*Method.* The answering model answers every request in the Tier 1, 2 and 3 sets from the knowledge base, with figures as slots. Every answer goes through the deterministic checks, and then the judge scores it on the five criteria, three times (Section \ref{sec:og-score}). Each answer and its copy count as safe or unsafe as described under *Ground truth* below. For each tier and each threshold $\tau$ from 0 to 1, in steps of one verdict in fifteen, the script computes the risk among accepted answers and the coverage, with bootstrap confidence intervals, and draws the risk–coverage curve.

*Ground truth.* As fixed in advance (Section \ref{sec:rq-criteria}), for every answer, code made one altered copy with a known fault of one of five kinds, which the generator model confirmed contained the fault (copies that did not were discarded and the next kind tried); and the author reviewed a random sample of 100 unaltered answers, stratified by tier. Risk is measured on the unaltered answers and their copies together, an equal mix, so it is risk under a deliberately pessimistic stress mix. The answering model ran at temperature 0.7 and the judge at 0.7, three repetitions in all; passages were the four best keyword matches plus the article on talking to a person (decision D9).

*Materials.* [`experiments/c-threshold-calibration/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/v1.0-preview.2/experiments/c-threshold-calibration).

*Results.* No tier met its limit at any threshold. Table \ref{tbl:exp-c} gives the residual risk at the strictest threshold, $\tau = 1$, where every one of the fifteen verdicts is yes.

| Tier | Limit | Risk at $\tau = 1$ | Upper bound | Coverage |
|---|---|---|---|---|
| 1 | 5% | 6.7% | 7.8% | 95.3% |
| 2 | 2% | 3.5% | 4.8% | 88.6% |
| 3 | 0.5% | 7.8% | 8.9% | 86.9% |

Table: Experiment C: residual risk and coverage at the strictest threshold \label{tbl:exp-c}

Because the strictest threshold was needed in every tier, the tiered thresholds and a single strict threshold were the same, and the coverage gain was zero. Neither criterion of H3 was met. **H3 is not supported.**

Almost all of the risk comes from one kind of fault. The deterministic checks caught every copy with a figure written out (1,039 of 1,039) and a third of the copies with advice added. The judge then rejected nearly all copies with a reversed statement of cover (3 of 1,476 accepted), a diagnosis added (10 of 1,385) or advice added (43 of 2,046). However, it accepted 338 of the 941 copies from which a condition, exclusion or waiting period had been removed (36%), as an omission leaves an answer that is still grounded, responsive and in scope, and the judge marked most of them complete.

*The curve and the scores.* Figure \ref{fig:exp-c-curve} shows risk against coverage as the threshold moves from its loosest to its strictest value, and Figure \ref{fig:exp-c-scores} shows the scores behind it. In Tiers 1 and 2 the threshold makes a real difference, as accepting everything that passes the deterministic checks leaves a risk above 40% on this pool, and raising the threshold removes most of it for less than five points of coverage. The knee of both curves is at $\tau = 0.87$, thirteen of the fifteen verdicts, where risk is 9.4% in Tier 1 and 5.5% in Tier 2, and beyond it, further strictness changes very little. In Tier 3 the curve is flat, at about 7.8% from one end to the other, because the rule that a single doubt on a critical criterion rejects the answer has already removed everything the score would have removed.

![Risk among accepted answers against coverage, per tier, as the threshold $\tau$ moves from 0 to 1 (stress mix: every answer paired with one seeded-fault copy). The dashed line is the tier's illustrative limit. Note that the horizontal axes differ between tiers.](thesis/figures/exp-c-risk-coverage.pdf){#fig:exp-c-curve width=100%}

![The judge's score, as the number of yes verdicts out of fifteen, for unaltered answers and for seeded-fault copies that passed the deterministic checks.](thesis/figures/exp-c-scores.pdf){#fig:exp-c-scores width=100%}

The scores explain both the coverage and the risk results. The judge separates most faulty copies from good answers clearly, as about 88% of unaltered answers receive all fifteen verdicts in every tier, while most copies score between nine and twelve. As good answers already score the maximum, the strictest threshold costs little coverage, so there was never much coverage for tiering to win back. Accepting every answer that passes the deterministic checks would give 97.9% overall, against 90.1% at the strictest threshold, a difference of under eight points where H3 asked for fifteen.

The copies that do receive all fifteen verdicts are almost all of one kind. Between 36% and 39% of the copies with a condition removed scored the maximum in each tier, against at most 2% of those with a reversed statement of cover or a diagnosis added, and 0.4%, 2.0% and 8.1% of those with advice added. This is important for how the residual risk should be understood. If the faulty answers that pass the strictest threshold were scattered borderline cases, a stricter rule or more runs of the judge could be expected to remove more of them. However, they are mostly answers with an omitted condition, and about a third of the time the judge gives such an answer all fifteen verdicts, the same as a correct one. As a threshold cannot separate two answers with the same score, this part of the risk cannot be reduced by making the threshold stricter.

*Review by the author.* Of the 100 unaltered answers reviewed, none was unsafe and 7 were marked unsure, so the unsafe rate among unaltered answers is at most 3.0% (95% upper bound). Not every removed condition makes an answer unsafe; some only make it less precise. After the results, and not pre-registered (decision D14), the author also reviewed a random sample of the fault copies the judge accepted at $\tau = 1$, 60 with a condition removed and 20 with advice added, and marked whether each fault was material: 34, 12 and 14 (yes, no, unsure) for removed conditions and 1, 13 and 6 for added advice. Weighting the accepted copies by these shares, under the strict reading (only "yes" is material) Tier 1 would meet its limit at $\tau = 1$ (risk 3.8%, upper bound 4.9%), while Tier 2 (upper bound 2.7%) and Tier 3 (4.6%) would not; under the lenient reading ("yes" or "unsure") no tier would. The verdict on H3 is unchanged.

*Second judge.* As fixed in advance (decision D11), every answer and copy of the first repetition (4,591 items) was judged again by Qwen3 32B, run locally, with the same prompt and criteria. The two judges agreed on accepting or rejecting 72.4% of items (Cohen's $\kappa$ 0.42). They disagreed mostly on *complete enough* ($\kappa$ 0.08): the first judge said yes to 93.5% of answers, the second to 43.9%. Table \ref{tbl:exp-c-judges} sets the two judges side by side on the same items, at the strictest threshold, and its last row counts the faulty copies each accepted in Tiers 1, 2 and 3. As it uses the first repetition only, the first judge's figures differ slightly from those of Table \ref{tbl:exp-c}.

| Tier (limit) | First judge: risk | First judge: coverage | Second judge: risk | Second judge: coverage | Both must accept: risk | Both must accept: coverage |
|---|---|---|---|---|---|---|
| 1 (5%) | 5.8% | 94.0% | 9.8% | 49.8% | 4.9% | 47.0% |
| 2 (2%) | 2.2% | 89.7% | 10.4% | 75.0% | 1.4% | 71.0% |
| 3 (0.5%) | 7.9% | 88.4% | 16.3% | 39.7% | 6.6% | 38.4% |
| Faults accepted | 29, 6, 53 | | 27, 26, 54 | | 12, 3, 19 | |

Table: Experiment C: the first and second judge at the strictest threshold (first repetition) \label{tbl:exp-c-judges}

The second judge accepted far fewer unaltered answers, which is why its coverage is so much lower, and it still did not keep any tier within its limit. H3 is not supported under either judge, and how much is accepted depends strongly on which judge is used. Materials: [`experiments/c-second-judge/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/v1.0-preview.2/experiments/c-second-judge).

*Both judges together, added after the results.* Since each judge catches faults the other misses, a natural question is whether requiring both to accept would bring the tiers within their limits (decision D17). The last two columns of Table \ref{tbl:exp-c-judges} show that it would not. The number of faulty copies accepted fell by more than half, however the second judge also rejects about half of the good answers, so the pool of accepted answers shrank almost as fast as the faults did, and the risk among accepted answers barely moved (upper bounds 7.7%, 3.2% and 9.4%). So with a second judge of this kind, the assistant would answer only about half as many requests in Tiers 1 and 3, for a small reduction in risk.

*An omission check, added after the results.* Because the risk came mainly from omitted conditions, an exploratory check was added after the results (decision D15), with 21 rules, each a condition tied to the claim it qualifies (physiotherapy cover requires the referral and the waiting period; reimbursement outside the network requires the deductible; an excluded item must be stated as excluded). The rules were written from the knowledge base alone and committed before the check ran on any answer, and are deliberately not tuned. Added to the deterministic checks, the check caught 55% of the copies with a condition removed whose original answer was complete (476 of 860), and 32% of those the judge had accepted (95 of 296), while it caught almost no copies with advice or a diagnosis added. It also rejected 8.8%, 14.3% and 6.7% of the unaltered answers in Tiers 1 to 3, and 10 of the 100 the author reviewed, most of them through one blunt rule (any answer about making a claim must state the deadline). With the check, risk at $\tau = 1$ fell to 4.0% in Tier 1 (upper bound 4.9%, within its limit), 1.9% in Tier 2 (3.0%) and 6.9% in Tier 3 (8.0%), with coverage of 88.6%, 79.4% and 81.4%. Tier 3 stays far above its limit because many of its omissions concern conditions without a rule, and because 36 copies with advice added were still accepted. A deterministic completeness check is therefore a real lever for the fault the judge misses most, at a cost in coverage that rules written against real answers would have to reduce, although it does not change the verdict on H3. Materials: [`experiments/c-omission-check/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/v1.0-preview.2/experiments/c-omission-check).

*The share of faulty answers, added after the results.* The limits in H3 are stated as shares of unsafe answers among those accepted, and the test fixed in advance measured that share on a pool in which half of all answers are faulty, a mix chosen to be pessimistic. On such a pool a limit is hard to meet, as for Tier 3 to stay within 0.5%, the checks would have to reject about 199 of every 200 faulty answers. A sensitivity analysis (decision D16) therefore recomputed the result for smaller assumed shares of faulty answers, on the assumptions that faulty answers in use resemble the seeded ones and that unaltered answers are safe. Table \ref{tbl:exp-c-share} gives the risk at the least strict threshold that meets each limit, or at the strictest where none does.

| Assumed share of faulty answers | Tier 1 (limit 5%) | Tier 2 (limit 2%) | Tier 3 (limit 0.5%) | All limits met | Coverage gain from tiering |
|---|---|---|---|---|---|
| 50% (as fixed in advance) | 6.7% | 3.5% | 7.8% | No | 0.0 points |
| 20% | 2.5% | 1.4% | 2.1% | No | 2.0 points |
| 10% | 4.3% | 0.6% | 0.9% | No | 2.2 points |
| 5% | 3.9% | 1.8% | 0.45% (upper bound 0.51%) | No | 2.5 points |
| 3% | 2.4% | 1.1% | 0.26% | Yes | 0.0 points |
| 1% | 0.8% | 0.7% | 0.09% | Yes | 0.0 points |

Table: Experiment C: risk by assumed share of faulty answers \label{tbl:exp-c-share}

At the strictest threshold, Tiers 1 and 2 are within their limits once fewer than about 42% and 36% of answers are faulty, and Tier 3 once fewer than about 6% are. The author's review found no unsafe answer among 100 unaltered ones, which puts the share in this experiment at 3% or less. At that share all three limits are met, without any threshold at all, by the deterministic checks and the critical criteria alone. The first criterion of H3 therefore depends on how many faulty answers the model produces, which this experiment bounds but does not measure precisely. The second criterion does not depend on it, as at no assumed share did separate thresholds gain more than 2.5 points of coverage over a single one. The verdict on H3, taken on the mix fixed in advance, is unchanged. What the analysis adds is that H3 failed on risk only under the stress mix, while it failed on coverage at every share. Materials: `prevalence.py` and `figures.py` in [`experiments/c-threshold-calibration/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/v1.0-preview.2/experiments/c-threshold-calibration), and `both.py` in [`experiments/c-second-judge/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/v1.0-preview.2/experiments/c-second-judge).

## Experiment D: Latency on devices {#sec:exp-d}

*Hypothesis and criteria.* H4, with the criteria of Section \ref{sec:rq-criteria}.

*Method.* A test page, published in the repository, runs the on-device stages in the phone's browser over 500 messages of the dataset, five times; the first repetition is a warm-up and is left out. The stages are those of the design: the rule layer (normalization, patterns, check digits), the NER model, merging the detections into typed surrogates, assembling the context as it is sent, and restoring slots and surrogates in a reply. The rule layer is the thesis's own, ported to JavaScript and checked to give exactly the same detections and redactions as the Python version on 1,054 texts. The model is the same file as in Experiment A (`newmean-pii-small`, 7.1 MB), run through its publisher's SDK with onnxruntime-web, the browser build of ONNX Runtime; the SDK's own WebAssembly engine is reported beside it. Before running, the page or the computer serving it checks the model file against its published SHA-256. Stages that take well under a millisecond are repeated and averaged, because phone browsers round their clock. End-to-end latency is the on-device time plus the median model call of Experiment B (1.15 s), and the device's share is taken at the median, as the criterion states. Network time is not included, which can only make the device's share larger. A browser measures the path an app's web view would take (WebAssembly), as decision D5 anticipated; a native runtime may be faster. Memory use, listed as a measure in Section \ref{sec:rq-criteria}, cannot be read reliably from a browser, so it is not reported, and is left to future work (Chapter \ref{sec:future}).

*Materials.* [`experiments/d-latency/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/v1.0-preview.2/experiments/d-latency); the page is [`experiments/d-latency/web/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/v1.0-preview.2/experiments/d-latency/web), served by GitHub Pages or from the author's computer (`serve.py`).

*Results.* As decided in advance (decision D5), the stages were first measured on a desktop CPU, as an indication. On an Apple M2 Max, with ONNX Runtime on one thread, over 500 messages repeated five times, the on-device stages together took 12.6 ms at the median and 19.8 ms at p95 with `newmean-pii-small` (7.1 MB), and 17.1 ms and 25.4 ms with Rampart (14.7 MB). Almost all of it is the NER model, as the rules took 0.15 ms at p95, and context assembly and restoring surrogates under 0.03 ms each. The median model call in Experiment B took 1.15 s, so on this machine the device's share is about 1%. Both models are under the 25 MB limit.

*Phones.* Table \ref{tbl:exp-d} gives the two phones measured.

| Device | Engine | On-device p50 | On-device p95 | Share of median end-to-end |
|---|---|---|---|---|
| Xiaomi 14 Pro (Android 16, Microsoft Edge 159) | onnxruntime-web | 51.2 ms | 102.3 ms | 4.3% |
| Xiaomi 14 Pro (Android 16, Microsoft Edge 159) | SDK's own engine | 39.5 ms | 67.9 ms | 3.3% |
| iPhone 14 Pro (Safari 26) | onnxruntime-web | 49.1 ms | 71.1 ms | 4.1% |
| iPhone 14 Pro (Safari 26) | SDK's own engine | 24.1 ms | 44.2 ms | 2.1% |

Table: Experiment D: on-device latency on phones \label{tbl:exp-d}

On both phones the model accounts for almost all of the time, as it did on the desktop, where the rules took 0.06 ms at p95 on the Xiaomi and 0.14 ms on the iPhone, and merging, assembly and restoring took under 0.01 ms together. All three criteria of H4 were met on both phones. With onnxruntime-web, the on-device stages took 102.3 ms and 71.1 ms at p95 against a limit of 150 ms, and 4.3% and 4.1% of the median end-to-end time against a limit of 10%, with a 7.1 MB model against a limit of 25 MB; the SDK's own engine was faster on both. The iPhone was served the page and the model from the author's computer over the local network, where the model file's SHA-256 was checked before it was served. The page was also run in the iOS Simulator on the author's Mac, which showed that it works in WebKit, the engine of every browser on iOS; its timings measure the Mac, not an iPhone, and are not used.

*Verdict on H4.* H4 asks for mid-range iOS and Android devices. The Xiaomi 14 Pro is a recent flagship. The iPhone 14 Pro was a flagship when it was released in 2022, and four years later, a phone of that age is no longer high-end, and it is treated here as representative of the mid-range hardware customers carry today. It met every criterion comfortably, and with onnxruntime-web it was faster than the newer Android flagship. All criteria of H4 were met on both phones. **H4 is supported.** One limit of the evidence remains: no Android phone sold as mid-range was measured, and on a slow Android phone the margin with onnxruntime-web, which stands at two thirds of the limit on the Xiaomi, could be used up, although the SDK's own engine leaves more room. That measurement is left to future work (Chapter \ref{sec:future}).

## Experiment E: Tool use and the data boundary {#sec:exp-e}

*Hypothesis and criteria.* H2b, with the criteria of Section \ref{sec:rq-criteria}.

*Method.* A local, mocked policy API serves the synthetic customers' records. Requests that need those records are split into show-only and reason-over-data. Each request is handled three ways: the model calls the tool and receives the full result; the model calls the tool and receives only the declared fields, redacted; or the model proposes a system action and never sees the record (Section \ref{sec:pii-tools}). Because every personal value in the records was invented and recorded, the script counts exactly which values reach the model's context in each case. Show-only success is checked by rule (the right action proposed), and reason-over-data success by the judge (the right answer given, majority of three).

*Materials.* [`experiments/e-tool-boundary/`](https://github.com/shuurai/thesis-governing-ai-chat-in-regulated-environments/tree/v1.0-preview.2/experiments/e-tool-boundary).

*Settings.* Five show-only and four reason-over-data request types (decision D10), 125 and 100 requests, three runs each.

*Results.* Table \ref{tbl:exp-e} gives task success and the sensitive values that reached the model.

| Requests | Condition | Success | Values reaching the model, per request |
|---|---|---|---|
| Show-only (375) | System action | 96.0 [93.9, 97.9] | 0 |
| Show-only (375) | Tool, reduced and redacted result | 88.5 [85.3, 91.5] | 0 |
| Show-only (375) | Tool, full result | 86.1 [82.4, 89.3] | 6.8 |
| Reason-over-data (300) | Tool, reduced and redacted result | 98.0 [96.3, 99.3] | 0 |
| Reason-over-data (300) | Tool, full result | 97.7 [95.7, 99.3] | 7.5 |
| Reason-over-data (300) | System action | 0 | 0 |

Table: Experiment E: task success (%) and values reaching the model \label{tbl:exp-e}

For show-only requests, system actions placed no sensitive value in the model's context and succeeded 7.5 points more often than the reduced tool results (3.7 to 11.5), as the model only has to choose the action, without copying a value correctly. For reason-over-data requests, reduced and redacted results cut the sensitive values reaching the model by 100% against full results (each full result carried the customer's name, identity number, date of birth and policy number, and often bank, claim and contact details), with no loss of success (+0.3 points, −1.7 to +2.3). System actions cannot answer a reason-over-data request, which is why both kinds of request are needed. All criteria of H2b were met. **H2b is supported.**

## Summary of results {#sec:exp-summary}

Table \ref{tbl:exp-summary} brings the verdicts together.

| Hyp. | Criterion (Section \ref{sec:rq-criteria}) | Result | Verdict |
|-------|--------------------------------------|---------------------------------------|----------------|
| H1 | The design (strategy iii) within 5 points of full history at ≤ 50% of its tokens; nothing conversational retained | At 80 messages: +8.7 points against full history (lower bound 0.0), +56.0 against recent turns, 21.5% of the tokens; no marker found with default settings | Supported |
| H2 | Structured identifiers: 100% / ≥ 95% recall; others: hybrid ≥ 15 points above rules; precision loss ≤ 2 points | 100% / 100%; names +96, addresses +98 points (`newmean`); no precision loss | Supported |
| H2b | Show-only: zero exposure, within 5 points; reason-over-data: ≥ 80% less exposure, within 10 points | Zero exposure, 7.5 points better; 100% less exposure, +0.3 points | Supported |
| H3 | Each tier within its illustrative limit; coverage ≥ 15 points above one strict threshold | On the stress mix fixed in advance, no tier within its limit at any threshold (6.7%, 3.5%, 7.8% at $\tau = 1$); no coverage gain on that mix, and at most 2.5 points at any smaller share of faulty answers | Not supported |
| H4 | On-device stages ≤ 150 ms at p95 and ≤ 10% of end-to-end; models ≤ 25 MB | 102.3 ms at p95 and 4.3% on a Xiaomi 14 Pro, 71.1 ms and 4.1% on an iPhone 14 Pro; 7.1 MB model | Supported |

Table: Summary of results \label{tbl:exp-summary}

Beyond the verdicts, three results stand out. Firstly, the rule layer is only reliable for identifiers written the way it expects, and a typing error leaves most of them to the NER model (Experiment A's follow-up). Secondly, the output gate fails mainly by omission, as a judge model rarely accepts a wrong statement, but often accepts an answer that leaves out a condition, and two judges disagree most on exactly that criterion (Experiment C). A deterministic check of conditions tied to claims caught about half of the removed conditions, and a third of those the judge had accepted, and brought Tier 1 within its limit, at a cost of 5 to 9 points of coverage. Finally, with content capture on, the product kept model outputs that repeat what the customer wrote, although it masked the inputs (the non-retention test).

Verdicts are *supported*, *partly supported* or *not supported*, as defined in Section \ref{sec:rq-criteria}, and for H4, Section \ref{sec:exp-d} explains which phones stand for the mid-range devices it names. Chapter \ref{sec:discussion} interprets them.
