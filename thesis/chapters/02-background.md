# Background and Related Work {#sec:background}

**[YOU WRITE]**

::: guide
**AI-assisted draft (2026-12-07), written from the author's abstract and Chapter 1. Rewrite each section in your own words, then delete these blocks.** Every reference in this draft has been checked against its source, but read each one before you rely on it, and check legal points against the primary text. Places marked *[source needed]* still need a citation.

**Draft: chapter opening**

This chapter reviews the four bodies of work the thesis builds on. Section \ref{sec:bg-regulation} sets out the rules that constrain conversational AI in Hong Kong, with the EU and US regimes as points of comparison, and turns them into design constraints. Section \ref{sec:bg-architectures} looks at how conversational AI systems are usually built, and in particular where they keep memory. Section \ref{sec:bg-privacy-nlp} reviews techniques for detecting and protecting personal data in text. Section \ref{sec:bg-evaluation} reviews how LLM outputs are evaluated, and introduces the threshold dilemma at the centre of this thesis. Section \ref{sec:bg-summary} draws these together into the gap this thesis addresses.
:::

## Regulatory landscape {#sec:bg-regulation}

**[YOU WRITE]** **[DATA / SOURCE NEEDED]**

::: guide
**Draft**

*Hong Kong.* The baseline is the Personal Data (Privacy) Ordinance [@pdpo]. Data Protection Principle 2(2) requires a data user to take all practicable steps to ensure that personal data is not kept longer than necessary for its purpose, and section 26 requires the data to be erased once it is no longer required. Conversation history is personal data whenever it identifies a customer or can be linked to one. A chat log kept "in case it is useful later" therefore needs a purpose and a retention limit, like any other record.

AI-specific guidance has followed in quick succession. In June 2024 the Privacy Commissioner published the *Artificial Intelligence: Model Personal Data Protection Framework* [@pcpd-ai2024]. It applies to organisations that procure, implement and use AI systems, including generative AI, that involve personal data. It recommends a risk-based approach, human oversight in proportion to risk, and minimising the personal data used to customise or operate an AI model. In August 2024 the Hong Kong Monetary Authority extended its consumer-protection principles for big data and AI to generative AI in customer-facing applications [@hkma-genai2024]. Its expectations include a clearly defined scope for each application, the option for customers to opt out or ask for a human, and continuous monitoring of model output. The Digital Policy Office's *Generative AI Technical and Application Guideline* [@hkdpo-genai2025] adds technical and governance advice for developers, service providers and users of generative AI. For insurance in particular, the Insurance Authority has run an AI cohort programme with major insurers and, at the time of writing, is preparing an AI governance framework for the sector [@ia-ai-news2026]. *[Update this sentence when the IA framework is published.]*

*Points of comparison.* The EU General Data Protection Regulation sets out data minimisation and storage limitation as principles [@gdpr2016, Art. 5(1)(c), (e)]. It also gives a right to erasure [@gdpr2016, Art. 17] and requires data protection by design and by default [@gdpr2016, Art. 25]. It also matters for this thesis that pseudonymised data remains personal data under the GDPR [@gdpr2016, Recital 26]: replacing a name with a token reduces risk but does not take the data out of scope. The EU AI Act classifies AI used for risk assessment and pricing in life and health insurance, and for creditworthiness, as high-risk [@euaiact2024, Annex III]. In the United States, the HIPAA Privacy Rule limits the use and disclosure of health information to the minimum necessary and defines when health data counts as de-identified [@hipaa-privacy].

*Cross-sector frameworks.* NIST's Generative AI Profile [@nist-ai600-1] lists risks that generative AI creates or makes worse, among them data privacy and confabulation (plausible but false output). The OWASP Top 10 for LLM Applications [@owasp-llm2025] ranks sensitive information disclosure second among the security risks of LLM applications.

*What this means for design.* Across these regimes, five constraints recur. They shape the architecture in Chapter \ref{sec:architecture}:

| Constraint | Typical source | Design consequence |
|---|---|---|
| Keep only what the purpose needs, for as long as it needs it | PDPO DPP2(2); GDPR Art. 5 | Conversational content is not stored on the server by default |
| Erase on request or when no longer needed | PDPO s. 26; GDPR Art. 17 | Deletion must be complete and provable, including derived memory |
| Minimise personal data sent to AI models | PCPD framework; HIPAA minimum necessary | Redact or tokenise before any request leaves the customer's control |
| Monitor output and keep humans in the loop for high-risk cases | HKMA 2024; EU AI Act | Tiered output checks; human review and opt-out for high-risk answers |
| Show what happened | All of the above | Audit trail of decisions without retaining the conversation |
:::

::: guide
Original note: cite primary texts; add the Insurance Authority guidance for the jurisdictions you discuss. You may also want the FSTB's 2024 policy statement on responsible AI in financial markets and the SFC's November 2024 circular, if banking and investment settings are compared in Chapter \ref{sec:cases}.
:::

## Existing conversational AI architectures {#sec:bg-architectures}

**[YOU WRITE]**

::: guide
**Draft**

*Server-side memory.* The dominant pattern keeps the conversation and everything derived from it on the server. Retrieval-augmented generation [@lewis2020rag] grounds answers in documents fetched at query time, and the same retrieval machinery is commonly used to fetch past conversation. Research on long-term memory extends this. MemGPT [@packer2023memgpt] treats the context window like an operating system's main memory and pages information to and from external storage. Mem0 [@chhikara2025mem0] extracts, consolidates and retrieves salient facts from ongoing conversations, optionally as a graph. Practitioner frameworks such as LangChain, LlamaIndex and LangGraph [@langgraph] provide memory stores and checkpointers that, by default, sit with the application backend. *[source needed: framework documentation for the memory features you name]*

These approaches make assistants markedly better at long conversations. In each of them, though, the server holds a growing, searchable record of what the customer said and of facts inferred from it. Under the constraints in Section \ref{sec:bg-regulation}, that record needs a purpose, a retention period, an erasure process that reaches every derived copy, and protection as personal data. Inferred memories are harder to govern than raw logs. The customer never wrote them down, so they cannot easily know what is held or correct it.

*Isolated per-customer runtimes.* One way to contain the data is to give each customer a dedicated, isolated agent runtime, for example a virtual machine with its own storage. This bounds the blast radius but multiplies infrastructure and operating cost by the number of customers. That is hard to justify while the value of the feature is still unproven (Section \ref{sec:intro-motivation}).

*On-device models.* At the other extreme, the model itself runs on the phone. Mobile runtimes such as Core ML [@coreml], LiteRT [@litert] and ONNX Runtime [@onnxruntime] make this increasingly practical for small models. Keeping everything on the device solves retention, but it gives up the enterprise side. There is no central control of prompts and knowledge, no approved access to business systems such as policy or claims, limited model quality, and nothing for an auditor to inspect.

*Hybrid.* Between these sits a hybrid: state and privacy controls on the device, with inference and business tools on the server. This is the space this thesis works in. The question is not whether to split the system but where each kind of data should live, and what may cross the boundary.
:::

::: guide
Original note: critique why cloud-native fails compliance and why pure on-device lacks enterprise tooling.
:::

## Privacy-preserving NLP techniques {#sec:bg-privacy-nlp}

**[YOU WRITE]** **[DATA / SOURCE NEEDED]**

::: guide
**Draft**

*Why it matters for LLMs.* Text sent to a model can resurface. Carlini et al. [@carlini2021extracting] showed that a language model can be made to reproduce individual training examples, including personal information, through queries alone. Prompts and responses also pass through logs, traces and vendors. Keeping personal data out of what reaches the model is therefore a control in its own right, not just good hygiene.

*Detection.* Approaches fall into three groups. Rule-based detection uses patterns and checksums (credit card numbers with the Luhn check, IBANs with mod-97, national identity numbers with their check digits). It is precise and explainable for structured identifiers, but it cannot find names, addresses or free-text health details. Statistical named entity recognition (NER) learns to find such spans. Recent models such as GLiNER [@zaratiana2024gliner] can recognise entity types named at run time with a compact encoder, rather than a fixed label set. Hybrid systems combine the two. Microsoft Presidio [@presidio] is a widely used example, but it is built for server-side Python pipelines rather than a phone. Smaller PII models that fit on a device are compared in Chapter \ref{sec:pii}.

*De-identification is not anonymisation.* Lison et al. [@lison2021anonymisation] argue that removing predefined entity types, as NER does, is not enough to anonymise text. Identity can leak through combinations of details, and masking has to be weighed against how useful the remaining text is. The Text Anonymization Benchmark [@pilan2022tab] provides a corpus and metrics for measuring both sides. For this thesis the consequence is modest but important. Redaction lowers risk; it does not make conversational data anonymous, and the design must not treat it as if it did.

*Tokenisation.* Replacing a detected value with a surrogate (for example `[PERSON_1]`) keeps the sentence meaningful for the model while the real value stays behind. If the mapping is kept only on the device, the server sees surrogates throughout. This is pseudonymisation in the GDPR's sense, so the obligations in Section \ref{sec:bg-regulation} still apply to whatever is kept.

*Other techniques.* Differential privacy [@dwork2014dp] bounds what can be learned about any individual from aggregate results. Federated learning [@mcmahan2017fl] trains a shared model without collecting raw data centrally. Both address learning from many users' data. Neither protects the content of a single live conversation, so they are complementary to this thesis rather than alternatives.

*On-device inference.* Core ML, LiteRT and ONNX Runtime support quantised models on iOS and Android. In practice the limits are model size, which affects app download size, and latency per message. These limits decide which of the detection approaches above can run on the device, and are measured in Experiments A and D (Sections \ref{sec:exp-a} and \ref{sec:exp-d}).
:::

## Evaluation of LLM safety and reliability {#sec:bg-evaluation}

**[YOU WRITE]**

::: guide
**Draft**

*Three ways to check an answer.* Rule-based checks test what must always hold: a required citation is present, no personal data appears, a number matches its source, a forbidden phrase is absent. They are deterministic and auditable, but they can only check what can be written as a rule. Human review is the reference standard but does not scale to every turn. Using an LLM as the judge sits between the two. Zheng et al. [@zheng2023judge] found that a strong model's judgements agreed with human preferences about as often as humans agreed with each other. They also documented position, verbosity and self-enhancement biases. Liu et al. [@liu2023geval] showed that structured evaluation steps improve the alignment of LLM judges with human ratings.

*Judge independence.* Panickssery et al. [@panickssery2024self] found that LLM evaluators can recognise their own outputs and tend to rate them higher than outputs that human annotators judge equally good. This supports a design choice made in this thesis: the model that evaluates an answer should be a different model from the one that produced it.

*The threshold dilemma.* Rule checks and judges both produce verdicts that must be turned into a decision: show the answer, or not. Requiring every check to pass on every answer sounds safe. In practice it pushes the system towards narrow, scripted replies, because only those pass reliably, and the advantage of a generative model disappears. Accepting a lower pass rate keeps the answers natural but lets some unsafe ones through. Which of these is acceptable depends on the kind of answer: an error in a general explanation is not the same as an error in a coverage amount or a payment.

The machine-learning literature on selective prediction offers a useful way to frame this. A selective classifier may abstain when it is not confident. Its performance is described by a risk–coverage curve: the error rate on the cases it answers, plotted against the share of cases it answers [@geifman2017selective]. Raising the bar lowers risk but also lowers coverage. Transferred to conversational AI, "coverage" becomes the share of turns answered generatively rather than declined, deferred or replaced by a scripted reply. The question becomes where on that curve each kind of answer should sit. Chapter \ref{sec:output-governance} develops this into a risk-tiered acceptance framework, and Experiment C (Section \ref{sec:exp-c}) measures the curve.
:::

::: guide
Original note: this is the core theoretical tension of the thesis. Set it up here; resolve it in Chapter \ref{sec:output-governance}.
:::

## Summary and research gap {#sec:bg-summary}

**[YOU WRITE]**

::: guide
**Draft**

Each body of work reviewed here solves part of the problem. Memory architectures make assistants useful over long conversations, but they assume the server keeps the memory. On-device runtimes make local processing feasible, but on their own they lack enterprise control. PII detection is mature on servers, but less studied within the limits of a phone, and it reduces rather than removes identifiability. LLM-as-judge evaluation scales, but it says nothing about how strict the verdict should be for different kinds of answer. Hong Kong's regulators, like those elsewhere, ask for minimisation, retention limits, monitoring and human oversight, but leave the architecture to the organisation.

No existing pattern combines these into a design for regulated, customer-facing chat. Such a design would keep conversational state on the device, keep the backend stateless for conversational content yet auditable, enforce data boundaries at the point of egress, and take an explicit, risk-tiered position on output thresholds. Chapter \ref{sec:problem} states this as a problem and sets out the research questions.
:::
