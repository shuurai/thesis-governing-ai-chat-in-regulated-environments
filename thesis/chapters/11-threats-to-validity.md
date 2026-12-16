# Threats to Validity {#sec:threats}

The results of Chapter \ref{sec:experiments} only hold under certain conditions, which this chapter sets out, together with what was done about each threat and what remains. It is organized by the usual four kinds of validity (construct, internal, external and conclusion), and ends with the author's position.

## Construct validity

*What counts as unsafe.* In Experiment C, unsafe answers are known from the seeded faults, which are unsafe by construction, and from the author's review of 100 unaltered answers. Seeded faults give clean labels, however they cover a narrow kind of error, as each copy contains exactly one fault of five chosen types, so the risk they measure is only the risk of those faults. Also, not every seeded fault is harmful, as the author judged 34 of 60 accepted copies with a condition removed to be material, and 1 of 20 with advice added (Section \ref{sec:exp-c}). The review of unaltered answers was done by the author alone, and as the second annotator proposed in the plan was not available, there is no measure of agreement. Finally, the pool mixes every answer with a faulty copy, one to one, so the measured risk is the risk under a deliberately pessimistic mix, and is higher than real traffic would show.

*A criterion that could hardly be met.* The criteria of H3 were fixed before the experiment was run, which is what gives its verdict its weight. With hindsight, however, two features of those criteria made the hypothesis harder to support than was intended when they were written.

The first feature concerns risk. The limits are stated as the share of unsafe answers among those the assistant accepts, which is how an organization would naturally state them. They were then tested on a pool in which every answer was paired with a faulty copy, so that half of everything presented to the checks was faulty. That mix was chosen deliberately, to be pessimistic, but the author did not foresee its consequence at the time. On such a pool, Tier 3 can only stay within its limit of 0.5% if the checks reject about 199 of every 200 faulty answers, which neither judge tested here came near, and which may be beyond any judge available today.

The second feature concerns coverage. H3 required tiering to win back at least fifteen points of coverage compared with a single strict threshold. That figure assumed that a strict threshold would be costly, turning away many good answers that a looser threshold in the lower tiers could then recover. However, the judge gave its maximum score to nearly nine good answers in ten, so even the strictest threshold cost less than eight points of coverage in total. Therefore a gain of fifteen points was never available from tiering.

Neither feature was changed after the results, as changing a criterion once the outcome is known would defeat the purpose of fixing it in advance. Instead both are reported openly, together with a sensitivity analysis showing what the result would have been at smaller shares of faulty answers (Section \ref{sec:exp-c}), and the verdict is given exactly as the criteria require. Hence the failure of H3 should be read in two parts. The risk part failed under a test far more severe than ordinary use, while the coverage part asked for a gain that a judge scoring most good answers at the maximum could not leave room for.

*Success judged by a model.* Task success in Experiment B and for reason-over-data requests in Experiment E, and every score in Experiment C, come from a judge model. Experiment C was judged again by a second model from another developer, and the two agreed only moderately (Cohen's $\kappa$ 0.42), and least on completeness ($\kappa$ 0.08). The second judge ran locally in a 4-bit quantized form, which may have lowered its quality, and part of the disagreement may come from that. Experiment B was not judged again, so its absolute success rates are tied to one judge, although its comparisons between strategies, all judged the same way, are less exposed.

*Exposure as a proxy for harm.* Experiment E counts the personal values that reach the model's context, which is the quantity the design controls. However, it is only a proxy, as a value that reaches the model is not necessarily retained or disclosed, and a value kept out of the model can still leak elsewhere.

*Absence of retention.* The planted-marker test is evidence for every place it searched, and each place was shown searchable with a planted canary. However, it cannot speak for places it did not search, i.e. the memory of running processes, the model provider (out of scope), and the backups, managed logs and monitoring of a production deployment, which a local deployment does not have (Section \ref{sec:audit-limits}). The raw files of the trace store are compressed by its engine and could not be searched directly, so only its tables were searched.

*Latency measured in a browser.* Experiment D runs the on-device stages in the phone's browser, the path an app's web view would take. A native runtime may be faster or slower. End-to-end time adds the median model call of Experiment B but not the network, which can only make the device's share of the median end-to-end time larger.

*Coverage.* In the design, coverage also counts an accepted regenerated answer in Tiers 1 and 2 (Section \ref{sec:og-fallbacks}). Experiment C measured first attempts only, so its coverage for those tiers is a lower bound, and a different fallback ladder would give a different coverage.

## Internal validity

*Judge bias.* A model judging answers may favor its own outputs [@zheng2023judge; @panickssery2024self]. The judge (GLM 5.3 Flash) comes from a different developer than the answering model (DeepSeek), and the second judge (Qwen3) from a third. The disagreement between the two judges shows that the choice of judge matters, which the results report, but cannot resolve.

*The same model writes the data and the answers.* The generator that wrote the customers' side of the conversations is the same model as the one that answers them (decision D2). It never sees its own answers as input, but its style of writing questions may suit its style of answering them.

*Rules and identifiers from one specification.* The synthetic identifiers were written in the formats the rule layer was built for, so the rules' recall of 100% shows coverage of those formats (Section \ref{sec:exp-a}). The follow-up with typing errors and free-form formatting was added for this reason, and it shows that the rules alone miss most mistyped identifiers.

*A design advantage built into Experiment B.* Only the design's strategy carries memory items from earlier conversations, so on questions about those items it is bound to do better. The comparison on questions about an early turn of the same conversation, where full history has the fact, is reported separately and does not show the design within 5 points of full history.

*Checks added after the results.* Several analyses were added after the results they follow: the robustness check on mistyped identifiers (decision D13), the review of the severity of accepted faults (D14), the omission check (D15), the sensitivity to the share of faulty answers (D16), and the curve, the score distribution and the two judges together (D17). They are labeled as such, are reported beside the verdicts and do not change them, and the rules of the omission check were committed before they were run on any answer. However, each analysis added after the fact is another opportunity to find a favorable reading, so the three that soften H3's failure (D14 to D16) should be weighed with that in mind, especially as none of them has been tested on fresh data.

*Models that change.* Hosted models can change behind a stable name. Each run records the model, provider, settings and date in its manifest, and every model call is cached, so the analyses can be rebuilt from the recorded outputs, but a new run may not reproduce them exactly.

## External validity

*Synthetic conversations.* Real customers write identifiers, symptoms and questions in ways a generator does not foresee, and Experiment A's follow-up shows how much the rule layer depends on format. Also, the knowledge base is small (20 articles), so retrieval is easier and omissions are fewer than with an insurer's real documentation.

*One language, one market.* The experiments are in English, with Hong Kong identifier formats and a fictional Hong Kong insurer. Language support is out of scope (Section \ref{sec:problem-scope}), and other jurisdictions weigh retention, erasure and oversight differently.

*Thresholds belong to an organization.* The risk limits in H3 are illustrative, so another organization can reuse the method of choosing a threshold per tier from a risk–coverage curve, but not the values found here.

*Devices.* Experiment D measured two phones, a recent flagship Android phone and a four-year-old iPhone that was a flagship when released. H4 names mid-range devices, and the verdict rests on treating the four-year-old iPhone as one. This is the author's judgment of what counts as mid-range today, instead of a measurement on a phone sold as such. As no mid-range Android phone was measured, the result does not extend to slower Android hardware. A run in the iOS Simulator only measured the author's computer, and is therefore not used. Each phone was measured once, in one session, by the author, and the results also depend on the model file and runtime versions recorded with each run.

*One case, one product.* Only insurance is evaluated, while banking and healthcare are discussed as applications (Chapter \ref{sec:cases}). Also, the non-retention test ran against a local deployment of the case product, and not against a production one.

## Conclusion validity

*Sample sizes and variation.* Each condition was run three times, and intervals are bootstrapped over questions. Repetitions of the same question are not independent, and the same strategy varied by up to 12 points between runs in Experiment B, so small differences between strategies are within noise. Tier 3's illustrative limit of 0.5% would need about 600 accepted Tier 3 answers with none unsafe to demonstrate (Section \ref{sec:rq-criteria}), however the observed risk was far above it, so the verdict does not depend on this.

*Many comparisons.* The chapters report many comparisons, without correction for multiplicity. The verdicts rest only on the comparisons fixed in advance, and the others are descriptive.

*Partial results.* Where a criterion was met only in part, the verdict says so and is not rounded up. For H4, which is reported as supported, the reading of "mid-range" on which that rests is stated with the verdict.

## The author's position

The author works on the products used as the primary case (Chapter \ref{sec:cases}), designed parts of the architecture being evaluated, reviewed Experiment C's answers and the severity of the faults the judge accepted, and ran the non-retention test against his own working copy of the product. Several things guard against bias. The hypotheses and success criteria were committed to the public repository before any experiment ran (tag `v0.2-preregistration`), every change to them is dated, explained and was made before the run it affects, the data are synthetic and published with the code and the raw outputs, the second judge was fixed in advance, and the method of the non-retention test, with its canaries, is published so that others can repeat it. Outside review is invited (`CONTRIBUTING.md`). Even so, a single person designed, ran and judged most of the work, which remains a limit on how far the results can be relied on.