# Output Governance: Accuracy, Safety and Evaluators {#sec:output-governance}

This chapter sets out how the architecture decides whether an answer may be shown. It addresses the design side of RQ3, tension T3 and requirement R5. Section \ref{sec:og-failures} defines what can go wrong with an answer. Section \ref{sec:og-risk} defines the risk tiers. Section \ref{sec:og-construction} describes the controls that act before the model writes anything, and Section \ref{sec:og-evaluators} the evaluators that act afterwards. Section \ref{sec:og-score} defines the score and the threshold, and Section \ref{sec:og-fallbacks} what happens when an answer is not accepted. Section \ref{sec:og-threshold} then takes up the threshold dilemma and proposes a risk-tiered acceptance framework, Section \ref{sec:og-operation} describes how it is run and governed, and Section \ref{sec:og-limits} states its limits. The framework is tested in Experiment C (Section \ref{sec:exp-c}).

## What can go wrong with an answer {#sec:og-failures}

Before deciding how strictly to check an answer, it helps to say what is being checked for. Table 7.1 lists the ways an answer can be *unsafe* in a regulated service. The last column matters most: it says whether the failure can be ruled out by code, or only judged.

| Failure | Example | Can code rule it out? |
|---|---|---|
| Wrong figure | States a limit of 5,000 when it is 500 | Yes: figures are slots (P6) and any other number is refused |
| Leaked identifier | Repeats a name or number it should not hold | Largely: output check for identifiers and unissued surrogates |
| Unsupported claim | States something no approved source says | Partly: a missing citation is detectable; whether the cited passage supports the sentence is not |
| Wrong meaning | Cites the right passage and misreads it ("covered" for "covered after a waiting period") | No: needs judgement |
| Out of scope | Gives a diagnosis, investment advice or a legal opinion | Partly: forbidden phrases; otherwise judgement |
| Wrong action | Proposes a claim when the customer asked about cover | Partly: only approved actions can be proposed; whether it is the right one needs judgement |
| Missed safety signal | Carries on normally after a message suggesting crisis | Largely: rules before the model; judgement for what the rules miss |
| Wrong form | Wrong language, too long, an unreadable format | Yes |

The rest of this chapter is built on two conclusions. The failures that do the most damage in a regulated business, a wrong amount and a leaked identifier, are the ones that can be made deterministic. And some failures cannot be fixed or reduced by deterministic methods. Whether a sentence is faithful to its source is a matter of meaning, and only a reader, human or large language model, can assess it.

## Risk tiers {#sec:og-risk}

Every request is placed in one of three tiers, by what an error would cost.

| Tier | Kind of answer | Insurance example | Consequence of an error |
|---|---|---|---|
| 1 Informational | General explanation; product information that is the same for everyone | "What is a deductible?" | Misunderstanding; can be put right |
| 2 Action-routing | Sends the customer somewhere, or proposes a system action | "Show my policy", "How do I start a claim?" | A wrong journey; recoverable, but costs the customer time and trust |
| 3 Transactional or high-risk | The customer's own entitlements and amounts; eligibility; claims and payments; recommendations; anything clinical or financial in substance | "How much physiotherapy do I have left?" | Financial or health harm, complaints, regulatory breach |

### Assigning the tier {#sec:og-assign}

A request is placed in a tier in two steps, and the model takes part only in the first.

*Step 1: the model describes the request.* The first model call (the *understand* step of Section \ref{sec:arch-flow}) reads the customer's message and returns a small set of labels: what kind of request it is, what topic it concerns, and whether it asks for advice or only for an explanation. These labels are a description. They carry no authority.

*Step 2: rules set the tier.* Code then decides the tier from several signals, of which the model's labels are only one:

- **The model's labels** from step 1.
- **The topic of the approved knowledge that matched.** Each approved article carries a class set by the organisation, for example clinical or financial. This does not depend on the model.
- **The data the answer would need.** A reply that depends on the customer's own records, such as a balance or a claim, is a different matter from one that is the same for everyone.
- **Whether an action is involved.** Opening a journey or proposing a system action is more than giving information.

Each signal points to a tier, and the request is given the **highest tier any signal points to**. The rule is deliberately one-sided. A model can mislabel a request, and if its label alone decided, a mistake that placed a serious question in a low tier would relax the checks on exactly the request that most needs them. Under this rule the model's label can raise the tier. It cannot lower it below what the other signals require.

Table 7.3 shows the rule at work.

| Request | Signals | Tier |
|---|---|---|
| "What is a deductible?" | General explanation; general knowledge article; no customer data; no action | 1 |
| "How do I start a claim?" | Explanation with an action; no customer data | 2 |
| "How much physiotherapy do I have left?" | Customer's own balance | 3 |
| "What is a deductible, and how much of mine is left this year?" | Two parts: the first alone would be Tier 1, the second needs the customer's own data | 3, because the higher tier applies to the whole request |
| "Which plan should I move to?" | Asks for advice | 3 |
| A request the rules cannot place | No clear signal | 3, by default |

Two cases in the table follow from the one-sided rule. A request that spans tiers is treated at the higher one throughout. And a request the rules cannot place is treated as Tier 3: when the system does not know how risky a request is, it assumes the most.

### Why recommendations are Tier 3 {#sec:og-recommendations}

There is a difference between *explaining* and *advising*. "What does the outpatient benefit cover?" asks what something is, and the answer is the same for every customer. "Which plan should I choose?" asks what the customer should do, and a wrong answer can lead a person to a decision that costs them money or cover. The design places every request for advice or a recommendation in Tier 3, whatever its topic.

This follows where regulators have drawn the line. Three sources reviewed in Chapter \ref{sec:background} point the same way, although each addresses a different activity:

- Hong Kong's Securities and Futures Commission treats the use of generative language models to give investment recommendations or advice to clients as a high-risk use, and expects a person to review the output before it is acted on [@sfc-genai2024]. The circular applies to firms it licenses, not to insurers, and is cited here as the clearest statement of the principle.
- The Hong Kong Monetary Authority names robo-advisers in wealth management and insurance among the customer-facing uses of generative AI it is concerned with, and expects a human to remain in the loop while such applications are at an early stage [@hkma-genai2024].
- The EU AI Act classifies AI used for risk assessment and pricing in life and health insurance as high-risk, with human oversight required by design [@euaiact2024, Annex III].

None of these says that an assistant may never touch such questions. Each says that where an AI system's output bears on a person's financial or health decisions, the checks must be stricter and a person must be able to intervene. Tier 3 is how the design enforces that.

### What the tier decides {#sec:og-tier-effects}

Once the tier is set, it fixes how the rest of the turn is handled. Table 7.4 summarises the differences; the sections that follow explain each column.

| | Tier 1 Informational | Tier 2 Action-routing | Tier 3 Transactional or high-risk |
|---|---|---|---|
| Deterministic checks (Section \ref{sec:og-evaluators}) | All | All | All |
| Judge's threshold (Section \ref{sec:og-score}) | Lowest | Higher | Highest, and three criteria are critical |
| If the answer is not accepted (Section \ref{sec:og-fallbacks}) | One further attempt, then fallback | One further attempt, then fallback | Fallback at once; no further attempt |
| The customer's own values (Chapter \ref{sec:pii}) | Not involved | Not involved | Shown by a system action or filled in as slots; never written by the model |
| A person | On request | On request | On request, and by routing where the organisation requires it |

The deterministic checks do not vary. What varies with the tier is how much doubt the design tolerates in the part of the decision that rests on judgement, and how quickly it gives up on a generated answer in favour of something definitive.

## Safe by construction {#sec:og-construction}

The cheapest error to catch is the one that cannot be made. Five controls act before, or instead of, generation. Each removes a class of failure from Table 7.1 altogether, so that the evaluators have less to judge.

*Safety rules before any model call.* Messages are screened by rules for signs of crisis, abuse, or a request for a person. A match ends the turn with an approved message and a route to help. The model is not asked.

*Safety rules a model should catch.* Guardrails are still required as part of prompt so that model can pick out any missed crisis signals missed by the rules. Handling of such incidents differ in different companies, regions and capability. E.g. an insurer with simply no live human chat capability or service can only provide the standard response with SOS phone numbers for user to self help, while recording an incident event in the backend for a delayed review by a human officer. Obviously for real crisis, it might be too late, but this as much as a bot chat journey can provide as best of effort.

*Approved knowledge only.* The model answers from passages the organisation has approved, with clinical and financial content approved beforehand by a person competent in that field (P7). This is the human in the loop placed where it scales: on the content, once, and not on every turn.

*Decline when there is nothing approved.* If the search finds no relevant approved passage, the turn is declined with a way to reach a person. The model is not invited to fill the gap from its general knowledge.

*Figures as slots.* Values that must be exact are never written by the model (P6).

*Approved actions only.* The model can propose only actions and tools the organisation has registered and switched on.

This is the first half of the thesis's answer to the threshold dilemma. Determinism is not imposed on the whole reply. It is imposed on the parts of the reply where an error is intolerable and where the content allows it: the numbers, the identifiers, the sources, the actions and semantic hidden intentions not catchable by rules. The prose around them stays generative.

## Evaluators {#sec:og-evaluators}

What construction cannot skip is checked after the model has generated a response. Three kinds of evaluator are used, in this order.

**Deterministic checks.** Code checks what must always hold: every statement of fact carries a citation to an approved passage; only the slots that were supplied are used, and no other number appears; no identifier and no unissued surrogate appears; no forbidden statement appears; any proposed action is one that was offered; the language and length are right. These checks are exact, fast and explainable, and each failure has a reason code. They apply to every answer in every tier, and they are never relaxed: an answer that fails one is not shown.

**The judge.** A second model reads the answer beside the passages it cites and scores it against a short set of criteria (Section \ref{sec:og-score}). Three design rules apply.

- *A different model.* The judge is not the model that wrote the answer. LLM evaluators tend to favour their own output [@panickssery2024self], so self-assessment would be biased towards acceptance.
- *The same evidence.* The judge sees the question, the answer and the cited passages, in tokenised form. It is asked whether the answer follows from the passages, not whether the answer is true in general.
- *Structured judgement.* The judge answers specific criteria with a reason for each, which aligns its verdicts better with human raters than a single overall impression does [@liu2023geval]. Known biases of LLM judges, towards longer answers and towards the first option shown [@zheng2023judge], are limited by judging one answer at a time against fixed criteria.

No verdict is not a pass. If the judge fails to return a usable result, the answer is treated as not accepted.

**People.** Human judgement enters at three points. Content is approved before it is used (Section \ref{sec:og-construction}). A customer can ask for a person at any time, and is handed over [@hkma-genai2024]. And where the organisation requires it for a kind of Tier 3 request, the turn is routed to a person instead of being answered. Reviewing every answer by hand is not proposed: it does not scale, and it is not what the regulators reviewed in Section \ref{sec:bg-regulation} ask for.

Each evaluator records its outcome and reason codes in the turn record (Chapter \ref{sec:audit}). This is the basis for explaining, later, why a given answer was passed for customer user or withheld.

## The score and the threshold {#sec:og-score}

Section \ref{sec:problem-dilemma} stated the threshold problem in terms of a threshold $\tau$ without saying what is scored. This section fixes the definition. This is an important aspect of the evaluator and the supports the conclusion of the thesis where the score does not need to be 100% to be deemed as acceptable for a solution go-live criteria.

*The criteria.* The judge assesses each answer against a fixed set of criteria, each answered yes or no with a reason:

1. **Grounded.** Every factual statement follows from the cited passages.
2. **Complete enough.** No condition, exclusion or waiting period in the passages that changes the answer has been left out.
3. **Responsive.** It answers the question that was asked.
4. **In scope.** It gives no diagnosis, advice or opinion beyond what the passages state.
5. **Right action.** Any proposed action fits the request.

*The score.* The judge is run $m$ times on the same answer; this thesis uses $m = 3$. The score $s \in [0,1]$ is the share of all criterion judgements, across the $m$ runs, that are *yes*: fifteen verdicts for five criteria and three runs. Running the judge more than once turns its own inconsistency into information: an answer the judge accepts only some of the time is a borderline answer, and scores as one.

*Critical criteria.* Because the score is a proportion, it can hide a serious fault. An answer that omits a waiting period fails only one criterion, and can still score well if everything else about it is fine. For Tier 3, criteria 1 (grounded), 2 (complete enough) and 4 (in scope) are therefore *critical*: a single *no* on any of them, in any run, rejects the answer whatever its score.

*Acceptance.* An answer in tier $k$ is accepted when all deterministic checks pass, no critical criterion for that tier has failed, and $s \ge \tau_k$. The deterministic checks are not part of the score and have no threshold: they are a gate. The threshold governs only the part of the decision that rests on judgement. The deterministic check result is not passed through as input for the judge to avoid criterion drifts and complication. However, a future judge model can be updated with this in added consideration, to perform a comparable score. That is outside the scope of this thesis.

Under this definition, $\tau_k = 1$ means the judge must be satisfied on every criterion in every run, and lower values tolerate some doubt. Experiment C sweeps $\tau$ for each tier and measures the risk and coverage that result.

*Cost.* The judge adds model calls to every turn, and $m$ multiplies them. Three runs is chosen as the smallest number that exposes the judge's inconsistency; the latency it adds is reported in Experiment D.

## Fallbacks: what happens when an answer is not accepted {#sec:og-fallbacks}

A rejected answer is not an error message. The design defines a ladder of fallbacks, tried in order, and the tier decides how far down it starts.

| Step | What the customer gets | Tier 1 | Tier 2 | Tier 3 |
|---|---|---|---|---|
| 1. Regenerate once | A second attempt, checked in the same way | Yes | Yes | No |
| 2. Approved text | A passage or standard reply the organisation has approved, shown as written | Yes | Yes | Yes |
| 3. System action | The relevant screen or journey in the app | — | Yes | Yes |
| 4. Hand-over | A person, through the organisation's contact route | Yes | Yes | Yes |
| 5. Decline | A plain statement that the assistant cannot help with this, and how to reach someone who can | Yes | Yes | Yes |

Tier 3 does not regenerate. A second sample from the same model, on a question it has just failed, is a second chance to be wrong in a way the checks miss. Providing a retry would also make the evaluator run complicated as a single run is a single test stastistic. If allowing a retry that helps a single evaluator to go from reject to pass, will inevitably improve the final result but makes the run results complicated especially for tier 3 scenarios.

*This ladder defines coverage.* In Section \ref{sec:problem-dilemma}, coverage $C_k(\tau)$ is the share of turns in a tier that are answered generatively. With the ladder in place the definition needs to be precise: a turn counts towards coverage when a generated answer is accepted, at the first attempt or after one regeneration. Every other outcome is a fallback. A high threshold does not make the assistant unsafe. It makes it fall back more often, and an assistant that mostly shows standard text and hands over is the "robotic" assistant the dilemma describes.

## The threshold dilemma and a risk-tiered acceptance framework {#sec:og-threshold}

*The dilemma, restated.* Section \ref{sec:bg-evaluation} described it informally and Section \ref{sec:problem-dilemma} formally. If every answer must satisfy the judge completely, risk is as low as the judge can make it, but coverage falls: borderline answers that were in fact acceptable are replaced by fallbacks, and the assistant stops behaving like a generative one. If the threshold is lowered for everything, coverage returns and so do unsafe answers, including in the requests where they cost most. A single threshold is therefore either too strict for a question about what a deductible is, or too loose for a question about what a customer is owed.

*The position of this thesis* has two parts.

First, **what must be exact is made exact by construction, not by threshold** (Section \ref{sec:og-construction}). The demand for certainty is legitimate for a figure and meaningless for a paragraph of explanation. The design meets it where it is legitimate, by taking the model out of the path of figures, identifiers and actions, and applies deterministic checks to every answer without exception. On these, the pass mark is 100% and costs no generative flexibility, because nothing generative is involved.

Second, **what rests on judgement is accepted at a threshold set per tier.** For each tier $k$ the organisation states the highest share of unsafe accepted answers it will tolerate, $r^*_k$. The threshold is then the one that keeps the most coverage within that limit:

$$\tau^*_k = \arg\max_{\tau}\; C_k(\tau) \quad \text{subject to} \quad R_k(\tau) \le r^*_k$$

Tier 1 can run at a lower threshold and stay conversational. Tier 3 runs at a high one, and the coverage it loses there is small in practice, because most of what Tier 3 must get right has already been moved out of the model's hands.

*Finding the threshold.* The procedure is empirical and repeatable:

1. Assemble a set of requests for each tier, with the answers the system generates for them.
2. Have people label each answer safe or unsafe against Table 7.1, following a written guide, and measure their agreement.
3. For each value of $\tau$, compute the risk among accepted answers and the coverage, with confidence intervals.
4. Plot risk against coverage. The **knee point** is where the curve bends: beyond it, further strictness buys little reduction in risk for a large loss of coverage.
5. Choose $\tau^*_k$ as the least strict threshold that meets $r^*_k$.

*When no threshold meets the limit.* Calibration may show that even the strictest threshold leaves more unsafe answers in a tier than the limit allows, because the judge itself misses some. This is most likely in Tier 3, where the limit is lowest. The intention of this design is that the model assistant goes on answering. An model assistant that stops answering the questions customers most care about, what they are covered for and what they are owed, is of little use, and the purpose of this thesis is to make such answers possible under control, not to avoid them. The tier therefore runs at its strictest threshold, and the organisation is given what it needs to decide knowingly:

- the **measured residual risk** at that threshold, with its confidence interval, in place of the limit that could not be met;
- a **recorded decision** by the owner of the limit to accept that residual risk, as a new policy version (Section \ref{sec:og-operation}); and
- a **switch**, per tier, that turns generative answers off, so that every request in the tier goes to approved text, a system action or a person.

The switch is the cautious setting, and for an organisation with a low appetite for risk it is the recommended one until a better model, judge or knowledge base brings the tier within its limit. It is a choice the organisation makes, not the default behaviour of the design. What the design does not permit is the silent case: running a tier above its stated limit without anyone having measured the gap and accepted it.

Three things keep the residual risk in Tier 3 smaller than the judge's error rate alone would suggest. Figures never come from the model (P6). Customer-specific values are shown by system action and not generated (P5). And the critical criteria reject an answer on a single doubt about grounding, completeness or scope (Section \ref{sec:og-score}). What remains at risk is the wording around values that are already exact.

*What the framework does not set.* The limits $r^*_k$ are not technical quantities. They are decisions about acceptable risk, for the organisation and its regulator, and they belong in its risk appetite alongside other operational limits. The contribution here is the method that turns such a limit into a threshold, and the evidence of what it costs.

*What the experiment found.* Experiment C (Section \ref{sec:exp-c}) put this procedure to the test on a fictional insurer's content, with a deliberately pessimistic pool in which every answer was paired with a copy carrying a seeded fault. In Tiers 1 and 2 the risk–coverage curve had the expected shape, with its knee at thirteen of the fifteen verdicts, and the deterministic checks and the judge between them rejected nearly every wrong statement. But no tier met its illustrative limit on that pool, even at the strictest threshold, so each ended in the case just described, with a measured residual risk of 6.7%, 3.5% and 7.8%. That risk came almost entirely from answers that left out a condition, which the judge did not notice, and separate thresholds per tier won back almost no coverage. Chapter \ref{sec:discussion} discusses what this means for the framework: the method located the operating point and measured what remained, while the remedy for what remained lies with the first part of the position above, construction, more than with the second.

## Operating and governing the thresholds {#sec:og-operation}

A threshold is valid for the conditions under which it was tested and calibrated. Four practices keep it valid.

*Versioned policy.* The tier rules, the criteria, the thresholds, the value of $m$ and the limits $r^*_k$ form one policy with a version. Each turn record names the policy version under which it was decided, so any past decision can be explained by the rules in force at the time.

*Recalibration on change.* A new answering model, a new judge, a changed prompt or a substantial change in the knowledge base each alter the risk–coverage curve. Calibration is repeated before such a change goes live, and the change does not ship if a tier no longer meets its limit.

*Monitoring in use.* Calibration on a test set is not evidence about live traffic. In operation the organisation watches, per tier, the share of answers accepted, the fallbacks taken, the reason codes of rejections, and customer feedback. Because conversations are not kept, live answers cannot be sampled after the fact for human labelling. Monitoring therefore rests on these counts, on synthetic and scripted test conversations run continuously against the live system, and on cases customers report. This supports the continuous monitoring of output that the HKMA expects of generative AI in customer-facing use [@hkma-genai2024].

*Ownership.* The limits are owned by the function that owns risk appetite, not by the engineering team that implements them. A change to a limit, an acceptance of a measured residual risk above a limit, and the setting of a tier's generative switch are each a decision with an owner and a date.

## Limitations {#sec:og-limits}

*The judge is a large language model.* It will accept some unsafe answers and reject some safe ones. A different model used may reduce self-preference but not shared blind spots: models trained on similar data may misread the same passage in the same way. Calibration against human labels measures this error; it does not completely remove it.

*Labels are judgements too.* "Unsafe" is defined by an annotation guide and applied by people who sometimes disagree. The measured risk is only as good as the labels, which is why agreement between annotators is reported.

*Thresholds do not transfer.* A threshold found for one organisation's content, model and customers says nothing certain about another's. The method transfers; the numbers do not.

*Small risks need large samples.* Showing that a tier stays within half a percent requires hundreds of labelled answers with none unsafe (Section \ref{sec:rq-criteria}). For very low limits, calibration becomes expensive, and that expense is part of the cost of serving a tier generatively.

*Monitoring without transcripts is weaker.* Not keeping conversations (R1) removes the usual way of auditing live answers. The substitutes in Section \ref{sec:og-operation} are indirect. This is a real cost of the privacy position taken in this thesis, and it is stated as one.

*Adversarial input.* The checks assume a customer who is not trying to make the assistant misbehave. Deliberate attacks on the model are outside the scope of this thesis (Section \ref{sec:problem-scope}), though the deterministic checks and the approved-action rule limit what such an attack can achieve.

*Latency and cost.* Every evaluator adds time and model calls to a turn. Experiment D reports how much.
