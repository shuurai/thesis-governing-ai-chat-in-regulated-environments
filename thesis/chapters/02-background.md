# Background and Related Work {#sec:background}

This chapter reviews the four bodies of work the thesis builds on. Section
\ref{sec:bg-regulation} sets out the rules that constrain conversational AI in
Hong Kong, with the EU and US regimes as points of comparison. Findings are
turned into design constraints. Section \ref{sec:bg-architectures} looks at how
conversational AI systems are usually solution designed and built, and in
particular where they handle short term and long term memory context. Section
\ref{sec:bg-privacy-nlp} reviews techniques for detecting and protecting
personal data (PII, PHI and others) including both text and numeric values.
Section \ref{sec:bg-evaluation} reviews how LLM outputs are evaluated, and
introduces the threshold dilemma at the center of this thesis. Section
\ref{sec:bg-summary} combines these discussions together into the gap this
thesis addresses.

The review starts with Hong Kong, as that has been the primary region of the author's professional experience up to the present.

## Regulatory landscape {#sec:bg-regulation}

_Hong Kong._ The baseline is the Personal Data (Privacy) Ordinance [@pdpo]. Data
Protection Principle 2(2) requires a data user to take all practicable steps to
ensure that personal data is not kept longer than necessary for its purpose, and
section 26 requires the data to be erased once it is no longer required.
Conversation history is deemed as personal data whenever it identifies a
customer or can be linked to one. Therefore, keeping chat logs "in case they are useful later", which is very common in chat bot projects, is not a valid reason, and the logs need a defined purpose and a retention limit like any other customer record.

AI specific guidance has followed rapidly. In June 2024 the Privacy Commissioner published the _Artificial Intelligence: Model Personal Data Protection Framework_ [@pcpd-ai2024], which applies to organizations that procure, implement and use AI systems/apps (including generative AI) that involve personal data. The framework recommends a risk-based approach with human oversight in proportion to the risk, and minimizing the personal data used to customize or operate an AI model. In August 2024 the Hong Kong Monetary Authority extended its consumer-protection principles for big data and AI to cover generative AI in customer-facing applications [@hkma-genai2024]. For a bank this means a clearly defined scope for each application, an option for customers to opt out or ask for a human, and continuous monitoring of the model output. The Digital Policy Office's _Generative AI Technical and Application Guideline_ [@hkdpo-genai2025] then adds technical and governance advice for developers, service providers and users of generative AI. For insurance in particular, the Insurance Authority has run an AI Cohort Programme with ten major insurers since August 2025, and in November 2026 its chief executive announced that it is preparing an AI governance framework for the sector [@ia-ai-news2026].

_Points of comparison._ The EU General Data Protection Regulation sets out data
minimization and storage limitation as principles [@gdpr2016, Art. 5(1)(c),
(e)]. It also gives a right to erasure [@gdpr2016, Art. 17] and requires data
protection by design and by default [@gdpr2016, Art. 25]. Important for this thesis, pseudonymized data remains personal data under the GDPR [@gdpr2016, Recital 26]. Hence replacing a name with a token reduces the risk, however the data is still in scope of the regulation. The EU AI Act classifies AI used for risk assessment
and pricing in life and health insurance, and for creditworthiness, as high-risk
[@euaiact2024, Annex III]. In the United States, the HIPAA Privacy Rule limits
the use and disclosure of health information to the minimum necessary and
defines when health data counts as de-identified [@hipaa-privacy].

_Cross-sector frameworks._ NIST's Generative AI Profile [@nist-ai600-1] lists
risks that generative AI creates or makes worse, among them data privacy and
confabulation (plausible but false output). The OWASP Top 10 for LLM
Applications [@owasp-llm2025] ranks sensitive information disclosure second
among the security risks of LLM applications.

_What this means for design._ The same five constraints come up across these regimes, and they are what shapes the architecture in Chapter \ref{sec:architecture} (Table \ref{tbl:bg-constraints}).

| Constraint                                                     | Typical source                          | Design consequence                                                   |
| -------------------------------------------------------------- | --------------------------------------- | -------------------------------------------------------------------- |
| Keep only what the purpose needs, for as long as it needs it   | PDPO DPP2(2); GDPR Art. 5               | Conversational content is not stored on the server by default        |
| Erase on request or when no longer needed                      | PDPO s. 26; GDPR Art. 17                | Deletion must be complete and provable, including derived memory     |
| Minimize personal data sent to AI models                       | PCPD framework; HIPAA minimum necessary | Redact or tokenize before any request leaves the customer's control  |
| Monitor output and keep humans in the loop for high-risk cases | HKMA 2024; EU AI Act                    | Tiered output checks; human review and opt-out for high-risk answers |
| Show what happened                                             | All of the above                        | Audit trail of decisions without retaining the conversation          |

Table: Design constraints that recur across the regimes reviewed \label{tbl:bg-constraints}

## Existing conversational AI architectures {#sec:bg-architectures}

_Server-side memory._ The dominant pattern used across industries today keeps the conversation and everything derived from it on the server. As access keys to LLM wrapped inference APIs and the nature of computer power required to host an LLM is high, and vector based database solutions all require server side control, therefore processing of input is the most feasible and economical in today's architectures. Retrieval-augmented generation (aka. RAG) [@lewis2020rag]
grounds answers in documents fetched at query time, and the same or similar types of retrieval
machinery is commonly used to fetch past conversations. Research and developments on long-term
memory extends this. MemGPT [@packer2023memgpt] treats the context window analogically like
an operating system's dynamic random access memory and pages information to and from external
storage. Mem0 [@chhikara2025mem0] extracts, consolidates and retrieves salient
facts from ongoing conversations, optionally as a graph. Practitioner frameworks
such as LangChain, LlamaIndex and LangGraph [@langgraph] provide memory stores
and checkpointers that, by default, sit with the application backend.

These approaches make assistants much better at long conversations. However, in each of them the server holds a record of what the customer said, and of facts inferred from it, that keeps growing and can be searched. Under the constraints in Section \ref{sec:bg-regulation}, such a record needs a clearly defined purpose, a retention period, an erasure process that reaches every derived copy, and protection as personal data. Inferred memories or constructed information are even harder to govern than raw logs. The customer never wrote them down, so they cannot easily know what is held, or correct a "note about the user" that was produced by an LLM or by deterministic logic, even though the note is based on inputs from the user's personal data.

_Isolated per-customer runtimes._ One way to contain the data is to give each
customer a dedicated, isolated agent runtime, for example a virtual machine with
its own storage. This limits the damage if one runtime is compromised, but the infrastructure and operating cost grow with the number of customers, which is hard to justify while the value of the feature is still unproven (Section \ref{sec:intro-motivation}).

_On-device models._ At the other extreme, the model itself runs on the phone.
Mobile runtimes such as Core ML [@coreml], LiteRT [@litert] and ONNX Runtime
[@onnxruntime] make this increasingly practical for small models and a directional movement in semiconductors to bring basic inference capabilities to the edge. Keeping everything on the device solves the retention problem, however the enterprise side is lost, i.e. no central control of prompts and knowledge, no approved access to business systems such as policy or claims, highly limited model quality, and nothing for an auditor to inspect.

_Hybrid._ Between these two sits a hybrid, where the crucial customer data state and privacy controls are on the device, while the advanced inference capability and business tools are on the server. This is where this thesis sits. Splitting the system is therefore a given, and the actual question is where each kind of data should live, and what is allowed to cross the boundary.

## Privacy-preserving NLP techniques {#sec:bg-privacy-nlp}

_Why it matters for LLMs._ Text or training data used to build a model can resurface through prompt engineering or prompt hacking. Carlini et al.
[@carlini2021extracting] showed that a language model can be made to reproduce
individual training examples, including personal information, through queries
alone. Prompts and responses also pass through logs, traces and vendors. Keeping personal data out of what reaches the model is therefore a security control on its own, and should be treated as more than data hygiene. This is the primary reason why vendors providing AI solutions are always assessed and declared as part of due diligence, whether or not customer data is used for training on the provided AI solution (model).

_Detection._ Approaches fall into three main groups. Rule-based detection uses
patterns and checksums (credit card numbers with the Luhn check, IBANs with
mod-97, national identity numbers with their check digits). Using regex and other detection algorithms it is precise and explainable for structured identifiers, but it cannot find names, addresses or free-text health details. Statistical named entity recognition (NER) learns to find such spans. Recent models such as GLiNER [@zaratiana2024gliner] use a compact encoder to recognize entity types that are named at run time, instead of a fixed label set. Hybrid systems combine both approaches, e.g. Microsoft Presidio [@presidio], which is widely used but built for server-side Python pipelines, not for a phone. Smaller PII models that fit on a device are compared in Chapter \ref{sec:pii}.

_De-identification is not anonymization._ Lison et al. [@lison2021anonymisation]
argue that removing predefined entity types alone, as NER defines, is not enough to anonymize text. Identity can leak through combinations of details, and masking
has to be weighed against how useful the remaining text is. The Text
Anonymization Benchmark [@pilan2022tab] provides a corpus and metrics for
measuring both sides. For this thesis, it means that redaction lowers the risk but does not make conversational data anonymous, therefore the design should never treat redacted data as anonymous.

_Tokenization._ Replacing a detected value with a surrogate (for example
`[PERSON_1]`) keeps the sentence meaningful for the model while the real value
stays behind. If the mapping is kept only on the device, the server sees
surrogates throughout. This is pseudonymization in the GDPR's sense, so the
obligations in Section \ref{sec:bg-regulation} still apply to whatever is kept.

_Other techniques._ Differential privacy [@dwork2014dp] bounds what can be
learned about any individual from aggregate results. Federated learning
[@mcmahan2017fl] trains a shared model without collecting raw data centrally.
Both are about learning from many users' data, and do not protect the content of a single live conversation. They are complementary to this thesis, not alternatives to it.

_On-device inference._ Core ML, LiteRT and ONNX Runtime support quantized models on iOS and Android, and some of them on embedded boards. In practice the limits are model size, which affects app download size, and latency per message. These limits decide which of the detection approaches above can run on the device, effectiveness versus efficiency, and are measured in Experiments A and D (Sections \ref{sec:exp-a} and \ref{sec:exp-d}). 

## Evaluation of LLM safety and reliability {#sec:bg-evaluation}

_Three ways to check an answer._ Rule-based checks test what must always hold: a
required citation is present, no personal data should appear, a number matches its source, a forbidden phrase is absent. They are deterministic, controllable and auditable, but they can only check what can be written or configured as a fixed rule. Human review is the reference standard, but it is impossible to scale to every turn of every conversation. An LLM used as the judge can sit between the two. Zheng et al. [@zheng2023judge] found that a strong model's judgments agreed with human preferences about as often as humans agreed with each other. They also documented position, verbosity and self-enhancement biases. Liu et al. [@liu2023geval] showed that structured evaluation steps improve the alignment of LLM judges with human ratings.

_Judge independence._ Panickssery et al. [@panickssery2024self] found that LLM
evaluators can recognize their own outputs and tend to rate them higher than
outputs that human annotators judge equally good. This is the reason why, in this thesis, the model that evaluates an answer is always a different model from the one that produced it.

_The threshold dilemma._ Rule checks and judges both produce verdicts that must
be turned into a decision: show the answer, or not. Requiring every check to pass on every answer is the obvious safe option. However, in practice it pushes the system towards narrow, scripted replies, as only those pass reliably, and so the advantage of having a generative model is lost. On the other hand, accepting a lower pass rate keeps the answers natural but lets some unsafe ones through. Which of these is acceptable depends
on the kind of answer: an error in a general explanation is not the same as an
error in a coverage amount or a payment.

A useful way to frame this comes from the machine-learning literature on selective prediction. A selective classifier may abstain when it is not confident. Its
performance is described by a risk–coverage curve: the error rate on the cases
it answers, plotted against the share of cases it answers
[@geifman2017selective]. Raising the bar lowers risk but also lowers coverage.
Transferred to conversational AI, "coverage" becomes the share of turns answered
generatively rather than declined, deferred or replaced by a scripted reply. The
question becomes where on that risk-coverage curve each kind of answer should sit. Chapter \ref{sec:output-governance} develops this into a risk-tiered acceptance framework, and Experiment C (Section \ref{sec:exp-c}) measures the curve.

## Summary and research gap {#sec:bg-summary}

Each body of work reviewed here solves part of the problem. Memory architectures make assistants useful over long conversations, however they assume the server keeps the memory. On-device runtimes make local processing feasible, while on their own they lack any enterprise control. PII detection is mature on servers and less studied within the limits of a phone, and in any case it reduces identifiability rather than removing it. An LLM-as-judge type of evaluator can scale, although it does not say how strict the verdict should be for different kinds of answers. Finally, Hong Kong's regulators, like those elsewhere, ask for minimization, retention limits, monitoring and human oversight, but leave the architecture to the organization.

No existing pattern today combines these into a design for regulated, customer-facing chat. Such a solution design would keep conversational state or critical PII/PHI data restricted under the GDPR and similar rules on the user's own device (edge); keep the backend stateless for these states and data classes; enforce data boundaries at the point of egress; and take an explicit risk-tiered position on output thresholds. Chapter \ref{sec:problem} states this as a problem and sets out the research questions explored in and beyond this thesis.
