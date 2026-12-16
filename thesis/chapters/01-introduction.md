# Introduction {#sec:intro}

The author (Shane, Fan Di) has worked in a government department in Australia and a global insurer in Hong Kong, and has engaged many MNC firms from a variety of industries while acting in technology director roles in consulting and in an insurance-oriented fintech startup.

Digital customer engagement has always been one of the most sought-after topics, yet its perceived value stays weak because of data, security and regulatory boundaries. Take a simple example from an insurer's app, where a customer asks whether a physiotherapy session is covered, and two messages later asks how much of the limit is left. For the assistant to answer the second question, it needs to remember the first one, know which policy the customer holds and keep track of what it has already answered. For most industries this is simply an engineering task. However, in insurance, banking and healthcare such memory is regulated personal data, therefore keeping it on a server and sending the message to an LLM through its inference API brings obligations on retention, erasure, audit and (in the AI jargon) explainability, which many organizations are not prepared to take on for a new and unproven feature.

This thesis asks whether that trade-off can be managed at scale. The position taken is that conversational memory can stay on the customer's own device (aka. on edge), while the backend remains stateless for conversational content but stateful for approved content, and is still fully auditable. In addition, the output checks should be calibrated to the risk of each kind of answer, instead of using a single test pass rate for everything. The thesis proposes this as an edge-first architecture, and tests parts of this solution design through controlled experiments.

The architecture is applied to various solutions by the author in his
professional work. Please note that while the key principles tested in this thesis are intended as a point of reference for any company under regulatory scrutiny, like retail banking, asset management and others, the initial footprints, samples and experiments detailed in this thesis are founded primarily on insurance scenarios.

This chapter sets out the motivation (Section \ref{sec:intro-motivation}), the
gap in existing work (Section \ref{sec:intro-gap}), the research objectives and
scope (Section \ref{sec:intro-objectives}) and the structure of the thesis
(Section \ref{sec:intro-structure}).

## Motivation {#sec:intro-motivation}

Enterprises in insurance, retail banking and healthcare are under pressure to show what large language models (LLMs) can achieve for their customers, and the most visible result is usually a chat-bot-like UI/UX embedded in an existing customer-facing app. For insurance as an example, it can be a concierge that answers policy questions, explains a bill or helps with appointment booking. Such projects usually run under broad strategic mandates such as "GenAI", "chatbot" or "agentic AI". Obviously, customers will compare them against the general-purpose assistants and the rule-based FAQs that they already use every day. Internal adoption of AI for operational and actuarial needs such as underwriting is outside the scope of this discussion.

Such projects trying to adopt LLMs will run into architectural friction from day one, due to data governance, security concerns and human safety controls. A chat assistant only becomes useful when it is able to remember things, e.g. what the customer said three turns ago, which policy they hold and what they asked last week. Additionally, because of the AI chat agents generally available on the market, general chit-chat raises the bar for the bare minimum perceived value, with user intents like the following (but not limited to): _how are you?_, _what day is today?_, _what can I eat tonight?_, _how much saving do I have left?_. Very often, this context is built from the customer's own information provided by the holding medium (mobile app, customer website, portals). In regulated sectors such as insurance, finance and health, regulations such as the GDPR and HIPAA restrict how the data behind exactly these simple intents is handled:

i. how much personal data may be collected and how long it may be kept
[@gdpr2016, Art. 5(1)(c) and (e)], ii. the duty to erase it on request
[@gdpr2016, Art. 17], iii. the expectation that only the minimum necessary
health information is used [@hipaa-privacy], iv. sector and local rules on
insurance, banking and generative AI [@hkdpo-genai2025]. v. EU AI Act adds
obligations where AI is used for risk assessment and pricing in life and health
insurance or for creditworthiness [@euaiact2024].

From practice, this tension often ends one of two ways. The project stalls
before launch because compliance cannot approve how customer data is kept on the
device and on the server, what of it is sent to the model, and the redaction,
evaluation and access controls required around that path. The same pattern is reported by industry surveys. In May and June 2024, 55% of 2,770 leaders told Deloitte that their organization had avoided certain generative AI use cases
because of data issues, and the concerns they rated highest were putting sensitive data into models, data privacy and data security (58%, 58% and 57% of leaders had at least a high level of concern)
[@deloitte-genai-q3-2024]. EIOPA reported the same from 347 European insurers, surveyed between May and July 2025, where data privacy and security, regulatory compliance (such as the GDPR) and a lack of skilled staff were the main hurdles to adoption. The insurers were taking a cautious, controlled approach, focusing on internal processes first with strong human oversight, and while 36% were developing customer-facing applications such as chatbots, most of these were still at the proof-of-concept stage [@eiopa-genai2026]. Or it launches with settings so strict (no memory, narrow
scripted answers) that customers find it worse than the free tools they already
know, like ChatGPT, Muse and Workbuddy. There are also numbers on the customer side, although these studies do not say that a compliance setting was the cause. In a November 2022 study of 1,554
people who had recently used a sales or support chatbot, 63% agreed that it lacked enough context about their situation or earlier interactions, and 66% that their question was often outside what it could help with [@forrester-cyara2023]. By 2026 customers were comparing against general-purpose tools, and Gartner found customers about three times as likely to
take a service issue to a third-party generative AI tool as to the company's own
chatbot, while use of company chatbots had barely changed since 2022
[@gartner-css2026]. In both cases the return on investment is under achieved, which makes it harder to get funding for the next AI initiative. In a separate 2026 survey, only 24%
of service and support leaders reported a positive financial return across their
AI use cases [@gartner-css2026]. Between Deloitte's first and third waves of
2024, the share of senior executives who still called their interest in
generative AI high or very high fell by 11 percentage points, and the firm noted
that interest can fade when early work does not pay off as soon as boards expect
[@deloitte-genai-q3-2024].

Some alternative solution approaches are too expensive to be viable. For
example, it is possible to give every customer an isolated, fully agentic
runtime (openclaw style) in a dedicated virtual machine with its own segregated data source,
containing the customer's data, model control and processing privileges, but
the cost and operational complexity are hard to justify when today the value of
the feature cannot yet be measured.

## Gap in current literature {#sec:intro-gap}

Most published chatbot architectures, and most of the frameworks practitioners
build on variations of RAG, require conversation history and context memory to be held on the server, in a database, graph or vector store managed by the application backend. Example frameworks include _LangChain, Pinecone,
LlamaIndex, RAGFlow, etc_. Research on on-device language models is mostly about running the model itself on the phone. That is not the problem discussed here, as this thesis keeps the _state_ (history and memory) on the device while the model still runs elsewhere. [EwokOS](https://github.com/MisaZhu/ewokos) is an example of a microkernel OS for edge computing and AI.

There is a lot of work on PII detection and de-identification, however most of it is evaluated on server-side pipelines, and very little under the size and latency limits of a mobile device. Similarly, work on LLM evaluation generally treats safety and quality as scores to maximize, and does not say much about what _acceptable_ failure rate is for different kinds of answers in a regulated service. Popular NER models and approaches are DeBERTa and BERT variants, while what is discussed in this thesis are specialized lightweight PII NER models available on Hugging Face, such as newmean-pii-small [@newmean-pii] (about 7 MB in its 4-bit form, 54 languages, Apache-2.0 license), Rampart [@rampart] (Latin-script languages only), Desert Ant Labs Redact [@desertant-redact] (European languages, with a commercial license above a usage threshold) and OpenMed's clinical PII models [@openmed]. Larger models such as GLiNER [@zaratiana2024gliner] and toolkits such as Presidio [@presidio] are too heavy for a phone, and are only candidates for the server side. Table \ref{tbl:pii-models} compares them.

While there are tools and libraries available for parts of the problem, and while organizations often rely on the customer agreeing to consents to get around e.g. GDPR Article 5, what is missing is an end-to-end pattern that combines the available technologies to achieve compliance natively in a customer-facing chat solution. So the gap today is a realistic solution that clearly defines and processes the states and data that regulations care about before they leave the device, ensures the backend counterpart and the LLM act as processors only (hence stateless for conversational content), adds redaction layers using NER-based PII redaction tools to strip any data (such as conversational history) of sensitive values before it leaves the device, and finally takes an explicit, risk-tiered position on how strict the output checks should be.



## Research objectives and scope {#sec:intro-objectives}

The aim of this thesis is to design and evaluate an architecture that lets
regulated organizations offer natural conversational AI with useful context, without keeping that context on their servers, and without processing critical personal data (PII/PHI), including but not limited to policy number,
IBAN, credit card, SWIFT code, passport, date of birth, driver license, NHS
number, national ID numbers. The research questions are set out formally in Chapter \ref{sec:problem}. In short, RQ1 asks where conversational memory should reside, RQ2 asks how personal, health and financial data can be kept inside its boundary at the point of inference, RQ3 asks how strict the output checks need to be for regulated use without losing the value of a generative model, and RQ4 asks whether all of this is feasible on ordinary mobile hardware.

The objectives are to:

i. design an edge-first architecture in which conversation history and memory
live on the user's device, and the backend keeps only append-only, hash-based
audit events and runs only approved tool chains; ii. design layered PII
redaction: a hybrid on-device redactor (deterministic rules with checks, plus a
small quantized NER model) that tokenizes sensitive string tokens before any request leaves the device, backed by further controls at each step of the server-side flow, including which tools the model executes and which the device executes; iii. design a risk-tiered output evaluation framework that
combines deterministic rule checks with semantic evaluation by a different LLM
from the one that answers; iv. evaluate these through controlled experiments on
synthetic conversations, measuring redaction effectiveness, context assembly
strategies, evaluator thresholds across three risk tiers, tool use at the data boundary, and end-to-end latency on mobile devices; v. show the architecture in a real setting, CareVoiceOS
and PATH by The CareVoice Limited, and discuss how it may be able to carry over
to retail banking and other healthcare settings.

**Scope.** The thesis covers text-based, customer-facing chat in regulated sectors (image input is limited to conversion to text), with insurance as the primary case. Training or fine-tuning of foundation models is not covered, and neither is voice input, which is left to future work. The regulations are used only to derive design constraints, therefore nothing in this thesis should be read as a legal, financial or medical opinion for any jurisdiction. Language support is also out of scope, as the experiments are run in English.

**Two kinds of context.** An assistant can use two kinds of context about a customer, and they are handled differently in this thesis (Section \ref{sec:problem-setting}). The first is the **customer edge context**, i.e. what the customer says to the assistant and whatever is derived from it (the conversation, its summary and remembered facts). This stays on the customer's device, and it is what this thesis and all of its experiments are about. The second is the **customer services context**, which is what the organization's services already hold about the customer (policies, claims, saved preferences) and any context built from that data. It stays on the backend under the organization's existing data governance. A working AI assistant may need it, so it is described as part of the design, however it is not evaluated here.

**Reference design.** The thesis should be read as a reference design. CareVoiceOS is its first implementation, and Section \ref{sec:arch-case} lists which parts are built today and which are still on the roadmap.

**Contributions.** The contributions of this thesis are i. an edge-first reference architecture for regulated conversational AI, ii. a layered PII governance design with an on-device hybrid redactor, iii. a risk-tiered evaluator framework and an analysis of the threshold dilemma, iv. an empirical evaluation on synthetic insurance conversations, and v. a case application to an insurance platform, with a discussion of how it carries over to retail banking and healthcare.

## Thesis structure {#sec:intro-structure}

The rest of the thesis is organized as follows. Chapter \ref{sec:background} reviews the regulatory landscape, existing conversational AI architectures, privacy-preserving NLP and LLM evaluation. Chapter \ref{sec:problem} states the problem, the research questions and the success criteria, which were fixed before any experiment was run. Chapter \ref{sec:architecture} presents the edge-first architecture. Chapters \ref{sec:pii}, \ref{sec:memory}, \ref{sec:output-governance} and \ref{sec:audit} then go through its parts one by one, i.e. PII governance at the inference boundary, memory and context management, output governance with the threshold dilemma, and auditability. Chapter \ref{sec:cases} applies the architecture to CareVoiceOS and PATH, and discusses banking and healthcare settings. Chapter \ref{sec:experiments} reports the experiments and their results, and Chapter \ref{sec:threats} the threats to their validity. Chapter \ref{sec:discussion} discusses the findings, Chapter \ref{sec:future} lists future work and Chapter \ref{sec:conclusion} concludes.

