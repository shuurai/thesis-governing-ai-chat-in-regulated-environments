# Discussion {#sec:discussion}

**[YOU WRITE]**

::: guide
**Draft**

Chapter \ref{sec:problem} set out a problem in the form of five tensions: between remembering and retaining, between protecting data and understanding it, between strict checks and useful answers, between accountability and keeping nothing, and between the tools an assistant needs and the boundary those tools can breach. Chapter \ref{sec:experiments} tested the parts of the proposed design that can be tested without real customers. This chapter asks what those results mean for the problem as it was posed. It first answers the four research questions, saying in each case how strong the evidence is and where it stops. It then returns to the ten requirements, draws out what an organisation building such an assistant could take from the work, sets out the limits of the design itself as distinct from the limits of the experiments, and considers how far the design carries beyond insurance.

The overall picture is mixed in a way that is itself informative. The parts of the design that decide *where data lives and what reaches the model* held up well: memory kept on the device served the assistant better than the full history at a fraction of its cost, nothing conversational was found on the backend, the redactor met its criteria, and tools could be used without moving customer data into the model's context. The part that decides *whether a generated answer may be shown* did not reach its targets. The reasons for that failure turned out to be specific, measurable and partly fixable, and they are perhaps the most useful result of the thesis for anyone who has to put such an assistant in front of customers.
:::

## Answers to the research questions {#sec:disc-rq}

**[YOU WRITE]**

::: guide
**Draft**

### RQ1: where memory and context should reside

The first question asked whether an assistant can keep its conversational memory on the customer's device, send the model only a context assembled there, and still answer well. Experiment B suggests that it can, and that under a realistic budget it does better than the alternatives. With 80 messages behind the final question and 1,500 tokens available for the conversational part of the context, the design answered 58.7% of the questions correctly, against 50.0% for the full history and 2.7% for the recent turns alone, while using about a fifth of the full history's conversational tokens. The criteria fixed in advance were met, and the second half of H1, that nothing conversational is kept on the backend, was supported by the planted-marker test against the case product with its default settings.

The result needs to be read with its structure in mind. Much of the design's lead comes from questions whose fact was kept as a memory item from an earlier conversation; the full history of the current conversation never contained it, so on those questions the comparison favours the design by construction. On questions about an early turn of the same conversation, where the full history did contain the fact, the design scored slightly below it (56.7% against 61.7%), and the interval of the difference is too wide to show that it stays within five points. What the evidence supports, then, is a more careful version of H1: a small, curated context of recent turns, a running summary and memory items is a better use of a fixed budget than either a growing transcript or a sliding window, and it is the only one of the three that carries knowledge across conversations at all. It does not show that a summary loses nothing; the summary is lossy, and the experiment measured how much.

Two further findings bear on how the memory should be used rather than where it should live. Sending only the memory items that share words with the question did worse than sending them all, by about eleven points at 80 messages, so a simple word match is not a safe way to select memory once the store grows. And the same strategy varied by up to twelve points between runs, which means that small differences between designs of this kind should not be trusted without repeated runs.

The answer to RQ1 is therefore that memory and context can reside on the device, with the backend keeping no conversation, without giving up usefulness, provided that the context sent to the model is assembled deliberately and the summary's losses are accepted and measured.

### RQ2: keeping data within its boundary

The second question had two parts: what the customer types, and what tools send and return. On the first, Experiment A supported H2. The rule layer found every structured identifier with a valid check digit, in plain and adversarial text, and the small NER model added what rules cannot reach: names, found 96.0% of the time, and addresses, 98.1%, with no loss of precision on structured identifiers and no condition or treatment removed. The model is small enough for a phone, at 7.1 MB. The choice of model mattered a great deal: the second candidate found only a third of the addresses, so a design of this kind has to be evaluated with the model it will ship, not with a category of models.

The result is less comfortable than the verdict suggests in one respect. The identifiers in the dataset were written in the formats the rules were built for, and the follow-up check showed what happens when they are not. A single wrong or transposed digit leaves about 60% of identifiers undetected by the rules, because the check digit no longer validates, and an extra or dropped character leaves almost all of them undetected; the rules are also case-sensitive. The hybrid with the stronger model recovered most of these, at 91% to 97%. The lesson is not that check digits are unhelpful, since they are what makes structured identifiers reliable when they are typed correctly, but that the rule layer must not be the only layer, and that what customers actually type is a different distribution from what a specification describes.

On tools, Experiment E supported H2b clearly. When a request only needs data to be shown to the customer, a system action executed on the device kept every personal value out of the model's context and succeeded more often than letting the model call a tool and copy the value back, because the model only has to choose the action. When the answer depends on reasoning over the data, reduced and redacted tool results kept the personal values out of the context completely, against seven or eight values per request with full results, and the answers were as good. The two mechanisms are complements, not alternatives: a system action cannot answer a question that needs reasoning, and a model-executed tool is unnecessary exposure when the data only has to be displayed. The design question T5 raised, who should execute a tool, therefore has an empirical answer for these request types, and it is a question an organisation should ask of every tool it exposes.

### RQ3: checks strict enough without collapsing value

The third question is the one the thesis set out to resolve, and the answer is the least positive. H3 was not supported. At every threshold, including the strictest, where all fifteen verdicts of the judge must be yes, no tier stayed within its illustrative limit: the measured risk was 6.7%, 3.5% and 7.8% for Tiers 1 to 3, against limits of 5%, 2% and 0.5%. Because the strictest threshold was needed everywhere, tiering produced no gain in coverage over a single threshold. In the terms of Section \ref{sec:og-threshold}, every tier ended in the case the framework anticipated but hoped to avoid: the limit cannot be met, the residual risk is measured, and the organisation has to decide.

The reason is specific and instructive. The deterministic checks caught every answer with a figure written in by hand and a third of those with advice added, and the judge rejected almost every answer with a reversed statement of cover, a diagnosis or advice. What it did not reliably catch was omission. It accepted about a third of the answers from which a condition, exclusion or waiting period had been removed, because such an answer remains grounded, responsive and in scope; only the criterion of completeness can catch it, and that was the criterion on which the judge was weakest. The second judge, from another developer, disagreed with the first most on exactly this criterion, saying yes to completeness less than half as often. In other words, the threshold dilemma as framed in Chapter \ref{sec:problem} turned out to rest on an assumption that did not hold: that a stricter threshold reliably buys lower risk. Beyond a point it does not, because the remaining errors are those the judge cannot see at any threshold.

Several results soften this conclusion without overturning it. The author found none of 100 unaltered answers unsafe, so the risk measured under the stress mix, in which every answer is paired with a faulty copy, is far above what ordinary traffic would show. Not every removed condition made an answer materially wrong; counting only those the author judged material, Tier 1 would have met its limit. And the exploratory omission check showed that the fault the judge misses can be targeted directly: a set of rules tying each condition to the claim it qualifies caught about half of the omissions and brought Tier 1 within its limit, at a cost of between five and nine points of coverage depending on the tier. None of these was part of the test fixed in advance, and none changes the verdict. Together, however, they suggest where the answer to RQ3 lies. Strictness that comes from a single model's judgement has a ceiling, and beyond that ceiling safety has to come from construction: from conditions recorded with the approved content and checked deterministically, in the same way that figures are already taken out of the model's hands. For Tier 3 in particular, the evidence supports the cautious setting described in Section \ref{sec:og-threshold}, generative answers switched off or limited to approved text until a better judge, better rules or a better model bring the tier within its limit, unless the owner of the limit records a decision to accept the measured residual risk.

### RQ4: feasibility on mobile hardware

The fourth question can only be partly answered. On a desktop processor the on-device stages took about 20 ms at p95, almost all of it the NER model, and the rule layer, context assembly and the restoring of surrogates took well under a millisecond together. On a phone, running in the browser as an app's web view would, the stages took 102 ms at p95 on a Xiaomi 14 Pro with ONNX Runtime and 68 ms with the model publisher's own engine, about 3% to 4% of the time a typical reply takes. The model, at 7.1 MB, is well within the size allowed. These figures meet every criterion of H4 on the one phone measured. But H4 names mid-range devices, and the phone measured is a flagship whose p95 already stands at two thirds of the limit; a phone half as fast could exceed it. Until an iPhone and a mid-range Android phone are measured, the honest answer is that the design is feasible on current flagship hardware with a comfortable margin, and probably, but not demonstrably, on mid-range hardware. **[EXPERIMENT REQUIRED]** Update this paragraph when the iPhone 14 and a mid-range Android phone have been measured.
:::

## Revisiting the requirements {#sec:disc-requirements}

**[YOU WRITE]**

::: guide
**Draft**

Chapter \ref{sec:problem} derived ten requirements, and Chapter \ref{sec:cases} set the case product against them as it stands. Table 12.1 returns to them with the evidence of the experiments. A requirement is marked *met* where the experiments or the case provide direct evidence, *partly met* where the evidence covers only part of it or holds with an important qualification, and *not evaluated* where the thesis gives the design but no test.

| Req. | Status | Evidence and qualification |
|---|---|---|
| R1 Edge context not kept on the backend | Met | No conversational marker found in any store, log or trace of the case product with default settings (Experiment B, non-retention test). With content capture switched on, model outputs that repeat what the customer wrote are kept for the capture period |
| R2 See and erase | Partly met | The design provides a memory view and erasure, and the product clears the conversation and destroys the customer's key; erasure across every copy was not tested |
| R3 Redaction before data leaves the device | Met, with a qualification | Every structured identifier and most names and addresses found (Experiment A); mistyped identifiers are left mostly to the NER model (follow-up A2) |
| R4 Useful, context-aware answers | Met | The design outperformed full history and recent turns at 80 messages (Experiment B), with the losses of the summary measured |
| R5 Checks in proportion to risk | Partly met | Deterministic checks and the judge rejected most faults, but no tier reached its illustrative limit (Experiment C); the residual risk is measured and the cautious setting is available |
| R6 Traceable without the conversation | Met by design | Turn records hold no text; the hash they keep is not keyed, so a guessed message can be confirmed against it |
| R7 Ordinary devices, acceptable latency | Partly met | Within the limits on one flagship Android phone (Experiment D); mid-range devices not yet measured |
| R8 No runtime per customer | Met by design | One shared, stateless backend per organisation (Chapter \ref{sec:cases}); cost was not measured |
| R9 Tool use within the boundary | Met | System actions and reduced results kept personal values out of the model's context without loss of success (Experiment E) |
| R10 Services context under governance | Not evaluated | Designed (Chapter \ref{sec:memory}) and built in the product; outside the experiments by scope |

The pattern is the same as in the case chapter, seen from the other side. The requirements about where data lives and what reaches the model are met, and the experiments give direct evidence for them. The requirement about the quality of what comes back, R5, is the one only partly met, and the one where the work points most clearly to what has to change. Two of the qualifications in the table, the content kept when capture is switched on and the unkeyed hash, were found by the non-retention test rather than predicted by the design. They are small and fixable, but they show why a requirement such as R1 needs a test that searches every place, and not only an inventory of what the system is supposed to write.
:::

## Practical implications {#sec:disc-implications}

**[YOU WRITE]**

::: guide
**Draft**

*When to choose an edge-first design.* The design suits an assistant that serves a customer through their own app, on their own device, where what the customer said in earlier conversations matters to later ones and where the organisation has strong reasons not to hold the conversation. That describes most customer-facing assistants in insurance, banking and healthcare. It suits less well the situations in which the device is not the customer's own or not the only place the conversation happens. On a shared device, memory on the device is memory shared with whoever else uses it. Where a customer expects the assistant to know on their laptop what they said on their phone, edge-held memory needs either synchronisation, which reintroduces a copy somewhere, or the server-side memory with the customer's key that the case product chose for long-term memory items (Section \ref{sec:memory-cross-device}). And where a human agent takes over the conversation, the agent's channel needs a transcript the design deliberately does not keep, so the hand-over has to carry what the agent needs, with the customer's knowledge. None of these is a reason against the design; each is a decision an organisation has to make knowingly.

*Cost and the return on investment.* Chapter \ref{sec:intro} argued that many assistant projects stall because their cost is hard to justify against a value that is hard to measure. The design addresses the cost side in two ways. It avoids running an isolated runtime per customer (R8), so its cost grows with use rather than with the number of customers. And it spends fewer tokens on context: the conversational part of the context in Experiment B was about a fifth of the full history's at 80 messages, and stays fixed however long the conversation grows. The experiments do not measure the value side, which is what an organisation would most like to know; what they show is that governance need not make the assistant worse, since the design's context answered better than the full history did.

*What should be a system action.* Experiment E gives a practical rule: if a request only needs data to be shown, the device should fetch and show it, and the model should only choose the action. This kept personal values entirely out of the model's context and was also the more reliable path. Only when the answer depends on reasoning over the data should the model see it, and then only the fields the task needs, with identifiers replaced. An organisation can apply this rule tool by tool, and the classification itself is worth recording, since it is a statement of which data the model may see for which purpose.

*Where the output checks need investment.* The clearest lesson of Experiment C is that a judge model is a weak guard against omission, and that two judges can disagree substantially about the same answers. An organisation should therefore calibrate thresholds with the judge it will actually run, on its own content, and repeat the calibration whenever the model, the judge or the knowledge base changes (Section \ref{sec:og-operation}). More importantly, it should move what it can out of the judge's hands. Figures are already handled this way, as slots filled from approved values. The omission check suggests that conditions can be handled in a similar way: recorded with the approved content as conditions attached to claims, so that an answer making the claim without the condition can be rejected deterministically. The check used in the thesis was deliberately coarse, and an organisation writing such rules against its own answers could expect to reduce its cost in coverage considerably.

*Settings that undo the design.* The non-retention test found that one setting, content capture for debugging, kept model outputs that repeated what customers wrote, even though inputs were masked as designed. This is a general lesson about governed systems: the guarantee is only as strong as the most permissive configuration in use. Settings that relax a guarantee should be visible, owned, time-limited and tested in the same way as the default, and masking customer text has to apply to what comes out of a model call as well as to what goes in.

*What regulators could take from this.* The design offers a regulator a different kind of evidence from a transcript: a record of each turn without its text, a planted-marker test that anyone can repeat, thresholds with measured residual risk, and decisions to accept that risk with an owner and a date. The Insurance Authority is reported to be preparing a framework for the governance of AI in insurance [@ia-ai-news2026]. If it follows the direction of other regulators in the region, it is likely to ask how an insurer knows what its assistant told customers and how it controls the risk of wrong answers. The thesis suggests that both questions can be answered without keeping conversations, but that the second requires the organisation to state its risk limits explicitly, which few organisations currently do for generated text.
:::

## Limitations {#sec:disc-limitations}

**[YOU WRITE]**

::: guide
**Draft**

The thesis proposes a governed design for regulated chat and tests it on one case. It does not claim a product ready for every sector or market, and the points below are limits of the proposition itself, as distinct from the limits of the experiments discussed in Chapter \ref{sec:threats}.

*Memory lives and dies with the device.* Keeping the conversation on the device means that a lost or replaced device loses it, unless the customer has chosen a form of backup. For a conversation this is often acceptable; for memory the customer relied on, it can be a real loss, and the design trades it for not holding the data centrally. Long-term memory items stored on the server under the customer's key soften this, at the cost of a second place in which customer data is kept.

*Redaction lowers identifiability; it does not remove it.* A message with every identifier replaced can still identify a person through what it describes: a rare condition, a specific event, a combination of details. The redactor reduces what the model sees, and the follow-up experiments show it can be defeated by formats it does not expect. It is one layer of protection, not a guarantee of anonymity, and the obligations that attach to personal data do not end when it has run.

*Some answers need the model to see data.* Reasoning over a customer's own record, such as working out what remains of a limit, requires the model to see at least part of the record. Reduced tool results keep that part small, but they do not make it zero, and the governance of which fields a task may see becomes as important as the redaction itself.

*The output checks depend on a model.* The judge is itself a model, with its own blind spots, and its verdicts changed substantially when another model was used. The design limits what depends on the judge, by taking figures and actions out of the model's hands, but what remains, the wording and completeness of answers, depends on a component that cannot be fully verified. The residual risk is measured rather than eliminated.

*Quality cannot be monitored by reading answers.* Because conversations are not kept, an organisation cannot sample last week's answers and read them. Monitoring rests on counts, reason codes, scripted test conversations and what customers report (Section \ref{sec:og-operation}). This is a genuine loss of oversight, accepted in exchange for not holding conversations, and Chapter \ref{sec:audit} discusses how much of it can be recovered.

*The design is only as strong as its configuration.* As the non-retention test showed, a single setting can keep what the design is meant not to keep. The design gives the controls; it cannot prevent an organisation from switching them off.
:::

## Reuse beyond insurance {#sec:disc-reuse}

**[YOU WRITE]**

::: guide
**Draft**

Chapter \ref{sec:cases} concluded that the parts of the design concerned with where data lives and what is recorded carry over to banking and healthcare unchanged, and that what differs between sectors is the mix of risk tiers and how much the separation of identifiers from content achieves (Section \ref{sec:case-carryover}). The experiments sharpen this in three ways.

In retail banking, structured identifiers are the core of the sensitive data: card numbers, account numbers and identity numbers, almost all of them with check digits. The rule layer is strongest exactly here, but the follow-up to Experiment A is a warning: a customer who mistypes one digit of a card number produces a string the check digit rejects, and the rules alone then let it through. A banking deployment would need the NER layer, or rules that treat a near-valid number in a card's context as a card, before relying on the redactor. Banking requests are also mostly Tier 3, since nearly every answer about money is one a customer may act on, so the result of Experiment C weighs more heavily there: a generative assistant in banking would, on the evidence of this thesis, run most of its answers from approved text and system actions, with generated wording around them.

In healthcare the separation of identifiers from content achieves least, because the content is the sensitive data. A message about symptoms is health data whether or not the patient's name is removed, and Experiment A deliberately left conditions and treatments in place because the answer needs them. What carries over strongly is the edge-held memory, which is more valuable in healthcare than in insurance because patients return to the same topics over long periods, and the audit without transcripts. Anything clinical would be Tier 3, and clinicians, not engineers, would own the approved content and the conditions attached to it; the omission check suggests a concrete form that ownership could take.

Across all three sectors, the parts of the design that held up in the experiments are those that do not depend on the sector: memory on the device, a backend that keeps no conversation, and tools that respect the data boundary. The part that did not reach its targets, the acceptance of generated answers, is the part whose difficulty grows with the share of high-risk requests. That is a reason for care in banking and healthcare, not a reason to exclude them.
:::
