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
introduces the threshold dilemma at the centre of this thesis. Section
\ref{sec:bg-summary} combines these discussions together into the gap this
thesis addresses.

Starting with Hong Kong, as that has been the primary region of the author's
professional experience up til present times.

## Regulatory landscape {#sec:bg-regulation}

_Hong Kong._ The baseline is the Personal Data (Privacy) Ordinance [@pdpo]. Data
Protection Principle 2(2) requires a data user to take all practicable steps to
ensure that personal data is not kept longer than necessary for its purpose, and
section 26 requires the data to be erased once it is no longer required.
Conversation history is deemed as personal data whenever it identifies a
customer or can be linked to one. A chat log kept "in case it is useful later"
therefore needs a purpose and a retention limit, like any other record.

AI specific guidance has followed and conformed rapidly. In June 2024 the Privacy
Commissioner published the _Artificial Intelligence: Model Personal Data
Protection Framework_ [@pcpd-ai2024]. It applies to organisations that procure,
implement and use AI systems/apps, including generative AI, that involve personal
data. It recommends a risk-based approach, human oversight in proportion to
risk, and minimising the personal data used to customise or operate an AI model.
In August 2024 the Hong Kong Monetary Authority extended its consumer-protection
principles for big data and AI to generative AI in customer-facing applications
[@hkma-genai2024]. Its expectations include a clearly defined scope for each
application, the option for customers to opt out or ask for a human, and
continuous monitoring of model output. The Digital Policy Office's _Generative
AI Technical and Application Guideline_ [@hkdpo-genai2025] adds technical and
governance advice for developers, service providers and users of generative AI.
For insurance in particular, the Insurance Authority has run an AI cohort
programme with major insurers and, at the time of writing, is preparing an AI
governance framework for the sector [@ia-ai-news2026]. _[Update this sentence
when the IA framework is published.]_

_Points of comparison._ The EU General Data Protection Regulation sets out data
minimisation and storage limitation as principles [@gdpr2016, Art. 5(1)(c),
(e)]. It also gives a right to erasure [@gdpr2016, Art. 17] and requires data
protection by design and by default [@gdpr2016, Art. 25]. It also matters for
this thesis that pseudonymised data remains personal data under the GDPR
[@gdpr2016, Recital 26]: replacing a name with a token reduces risk but does not
take the data out of scope. The EU AI Act classifies AI used for risk assessment
and pricing in life and health insurance, and for creditworthiness, as high-risk
[@euaiact2024, Annex III]. In the United States, the HIPAA Privacy Rule limits
the use and disclosure of health information to the minimum necessary and
defines when health data counts as de-identified [@hipaa-privacy].

_Cross-sector frameworks._ NIST's Generative AI Profile [@nist-ai600-1] lists
risks that generative AI creates or makes worse, among them data privacy and
confabulation (plausible but false output). The OWASP Top 10 for LLM
Applications [@owasp-llm2025] ranks sensitive information disclosure second
among the security risks of LLM applications.

_What this means for design._ Across these regimes, five constraints recur. They
shape the architecture in Chapter \ref{sec:architecture}:

| Constraint                                                     | Typical source                          | Design consequence                                                   |
| -------------------------------------------------------------- | --------------------------------------- | -------------------------------------------------------------------- |
| Keep only what the purpose needs, for as long as it needs it   | PDPO DPP2(2); GDPR Art. 5               | Conversational content is not stored on the server by default        |
| Erase on request or when no longer needed                      | PDPO s. 26; GDPR Art. 17                | Deletion must be complete and provable, including derived memory     |
| Minimise personal data sent to AI models                       | PCPD framework; HIPAA minimum necessary | Redact or tokenise before any request leaves the customer's control  |
| Monitor output and keep humans in the loop for high-risk cases | HKMA 2024; EU AI Act                    | Tiered output checks; human review and opt-out for high-risk answers |
| Show what happened                                             | All of the above                        | Audit trail of decisions without retaining the conversation          |
|                                                             |                                         |                                                                      |

## Existing conversational AI architectures {#sec:bg-architectures}

_Server-side memory._ The dominant pattern used across industries today keeps the conversation and everything derived from it on the server. As access keys to LLM wrapped inference APIs and the nature of computer power required to host a LLM is high, and vector based database solutions all require server side control, therefore processing of input is the most feasible and economical in today's architectures. Retrieval-augmented generation (aka. RAG) [@lewis2020rag]
grounds answers in documents fetched at query time, and the same or similar types of retrieval
machinery is commonly used to fetch past conversations. Research and developments on long-term
memory extends this. MemGPT [@packer2023memgpt] treats the context window analogically like
an operating system's dynamic random access memory and pages information to and from external
storage. Mem0 [@chhikara2025mem0] extracts, consolidates and retrieves salient
facts from ongoing conversations, optionally as a graph. Practitioner frameworks
such as LangChain, LlamaIndex and LangGraph [@langgraph] provide memory stores
and checkpointers that, by default, sit with the application backend.

These approaches make assistants markedly better at long conversations. In each
of them, though, the server holds a growing, searchable record of what the
customer said and of facts inferred from it. Under the constraints in Section
\ref{sec:bg-regulation}, that record needs a clearly defined purpose, a retention period, an
erasure process that reaches every derived copy, and protection as personal
data. Inferred memories or constructed information are harder to govern than raw logs. The customer never wrote them down, so they cannot easily know what is held, or to correct a "note about the user" that is an output by LLM or determinstic logic, even if the note is based data inputs from the user's personal data.

_Isolated per-customer runtimes._ One way to contain the data is to give each
customer a dedicated, isolated agent runtime, for example a virtual machine with
its own storage. This bounds the blast radius but multiplies infrastructure and
operating cost by the number of customers. That is hard to justify while the
value of the feature is still unproven (Section \ref{sec:intro-motivation}).

_On-device models._ At the other extreme, the model itself runs on the phone.
Mobile runtimes such as Core ML [@coreml], LiteRT [@litert] and ONNX Runtime
[@onnxruntime] make this increasingly practical for small models and a directional movement in semiconducts to bring basic inference capabilities to the edge. Keeping everything on the device solves retention, but it gives up the enterprise side. There is no central control of prompts and knowledge, no approved access to business systems such as policy or claims, highly limited model quality, and nothing for an auditor to inspect.

_Hybrid._ Between these sits a hybrid: crucial customer data state and privacy controls on the device, with advanced inference capability and business tools on the server. This is the space this thesis works in. The question is not whether to split the system but where each kind of data should live, and what may cross the boundary.

## Privacy-preserving NLP techniques {#sec:bg-privacy-nlp}

_Why it matters for LLMs._ Text or training data used to build a model can resurface through prompt engineering or prompt hacking. Carlini et al.
[@carlini2021extracting] showed that a language model can be made to reproduce
individual training examples, including personal information, through queries
alone. Prompts and responses also pass through logs, traces and vendors. Keeping
personal data out of what reaches the model is therefore a control in its own
right, not just data hygiene. This is the primary reason why vendors providing AI solutions are always assessed and declared as part of due diligence, whether if customer data is used for training or not on the provided AI solution (model).

_Detection._ Approaches fall into three main groups. Rule-based detection uses
patterns and checksums (credit card numbers with the Luhn check, IBANs with
mod-97, national identity numbers with their check digits). Using regex and other detection algorithms it is precise and explainable for structured identifiers, but it cannot find names, addresses or free-text health details. Statistical named entity recognition (NER) learns to find such spans. Recent models such as GLiNER [@zaratiana2024gliner] can recognise entity types named at run time with a compact encoder, rather than a fixed label set. Hybrid systems combine the two. Microsoft Presidio [@presidio] is a widely used example, but it is built for server-side Python pipelines rather than a phone. Smaller PII models that fit on a device are compared in Chapter \ref{sec:pii}.

_De-identification is not anonymisation._ Lison et al. [@lison2021anonymisation]
argue that removing predefined entity types alone, as NER defines, is not enough to anonymise text. Identity can leak through combinations of details, and masking
has to be weighed against how useful the remaining text is. The Text
Anonymization Benchmark [@pilan2022tab] provides a corpus and metrics for
measuring both sides. For this thesis the consequence is modest but important.
Redaction lowers risk; it does not make conversational data anonymous, and the
design must not treat it as if it did.

_Tokenisation._ Replacing a detected value with a surrogate (for example
`[PERSON_1]`) keeps the sentence meaningful for the model while the real value
stays behind. If the mapping is kept only on the device, the server sees
surrogates throughout. This is pseudonymisation in the GDPR's sense, so the
obligations in Section \ref{sec:bg-regulation} still apply to whatever is kept.

_Other techniques._ Differential privacy [@dwork2014dp] bounds what can be
learned about any individual from aggregate results. Federated learning
[@mcmahan2017fl] trains a shared model without collecting raw data centrally.
Both address learning from many users' data. Neither protects the content of a
single live conversation, so they are complementary to this thesis rather than
alternatives.

_On-device inference._ Core ML, LiteRT and ONNX Runtime support quantised models
on iOS, Android and embedded boards like Ardreno. In practice the limits are model size, which affects app download size, and latency per message. These limits decide which of the detection approaches above can run on the device, effectiveness versus efficiency, and are measured in Experiments A and D (Sections \ref{sec:exp-a} and \ref{sec:exp-d}). 

## Evaluation of LLM safety and reliability {#sec:bg-evaluation}

_Three ways to check an answer._ Rule-based checks test what must always hold: a
required citation is present, no personal data should appear, a number matches its source, a forbidden phrase is absent. They are deterministic, controllable and auditable, but they can only check what can be written or configured as a fixed rule. Human review is the reference standard impossible to scale to every request turn. Using an LLM driven mechanism as the judge can sit between the two. Zheng et al. [@zheng2023judge] found that a strong model's judgements agreed with human preferences about as often as humans agreed with each other. They also documented position, verbosity and self-enhancement biases. Liu et al. [@liu2023geval] showed that structured evaluation steps improve the alignment of LLM judges with human ratings.

_Judge independence._ Panickssery et al. [@panickssery2024self] found that LLM
evaluators can recognise their own outputs and tend to rate them higher than
outputs that human annotators judge equally good. This supports a design choice
made in this thesis: the model that evaluates an answer should be a different
model from the one that produced it.

_The threshold dilemma._ Rule checks and judges both produce verdicts that must
be turned into a decision: show the answer, or not. Requiring every check to
pass on every answer sounds safe. In practice it pushes the system towards
narrow, scripted replies, because only those pass reliably, and the advantage of
a generative model disappears. Accepting a lower pass rate keeps the answers
natural but lets some unsafe ones through. Which of these is acceptable depends
on the kind of answer: an error in a general explanation is not the same as an
error in a coverage amount or a payment.

The machine-learning literature on selective prediction offers a useful way to
frame this. A selective classifier may abstain when it is not confident. Its
performance is described by a risk–coverage curve: the error rate on the cases
it answers, plotted against the share of cases it answers
[@geifman2017selective]. Raising the bar lowers risk but also lowers coverage.
Transferred to conversational AI, "coverage" becomes the share of turns answered
generatively rather than declined, deferred or replaced by a scripted reply. The
question becomes where on that risk-coverage curve each kind of answer should sit. Chapter \ref{sec:output-governance} develops this into a risk-tiered acceptance framework, and Experiment C (Section \ref{sec:exp-c}) measures the curve.

## Summary and research gap {#sec:bg-summary}

Each body of work reviewed here solves part of the problem. Memory architectures
make assistants useful over long conversations, but they assume the server keeps
the memory. On-device runtimes make local processing feasible, but on their own
they lack enterprise control. PII detection is mature on servers, but less
studied within the limits of a phone, and it reduces rather than removes
identifiability. LLM-as-judge tyep of evaluator can scale, but it says nothing about how strict the verdict should be for different kinds of answer. Hong Kong's
regulators, like those elsewhere, ask for minimisation, retention limits,
monitoring and human oversight, but leave the architecture to the organisation.

No existing pattern today combines these into a design for regulated, customer-facing chat. Such a solution design would keep conversational state or critical PII/PHI/GDPR restricted data on the user's own device (edge); keep the backend stateless for these states and data classes; enforce data boundaries at the point of egress; and take an explicit risk-tiered position on output thresholds. Chapter \ref{sec:problem} states this as a problem and sets out the research questions explored in and beyond this thesis.
