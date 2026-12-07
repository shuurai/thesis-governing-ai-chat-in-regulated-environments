# Introduction {#sec:intro}

**[YOU WRITE]**

::: guide
**AI-assisted draft (2026-12-07), written from the author's abstract. Rewrite each section in your own words, then delete these blocks.** Check every legal reference against the primary text before you keep it. Places marked *[source needed]* need a citation or your own evidence.
:::

::: guide
**Draft: chapter opening** (sits before 1.1, no heading of its own)

A customer opens their insurer's app and asks whether a physiotherapy session is covered, then two messages later asks how much of the limit is left. To answer well, the assistant has to remember the first question, know which policy the customer holds and keep track of what it has already said. In most industries that memory is an engineering detail. In insurance, banking and healthcare it is regulated personal data, and keeping it on a server brings obligations on retention, erasure and audit that many organisations are not prepared to take on for a new and unproven feature.

This thesis asks whether that trade-off is unavoidable. It argues that conversational memory can stay on the customer's own device, that the backend can remain stateless for conversational content while still being fully auditable, and that output checks can be calibrated to the risk of each kind of answer rather than set to a single pass mark. It develops this as an edge-first architecture, tests its parts through controlled experiments, and applies it to CareVoiceOS Next and PATH by The CareVoice Limited.

This chapter sets out the motivation (Section \ref{sec:intro-motivation}), the gap in existing work (Section \ref{sec:intro-gap}), the research objectives and scope (Section \ref{sec:intro-objectives}) and the structure of the thesis (Section \ref{sec:intro-structure}).
:::

## Motivation {#sec:intro-motivation}

**[YOU WRITE]**

::: guide
**Draft**

Enterprises in insurance, banking and healthcare are under pressure to show what large language models (LLMs) can do for their customers. The visible result is usually a chat interface inside an existing customer-facing app: a concierge that answers policy questions, explains a bill or helps book an appointment. These projects tend to run under broad strategic mandates such as "GenAI", "chatbot" or "agentic AI", and they are judged against the general-purpose assistants customers already use every day.

Such projects run into an architectural tension early. A chat assistant becomes useful when it remembers: what the customer said three turns ago, which policy they hold, what they asked last week. That context is built from the customer's own data. Regulated sectors restrict exactly that: how much personal data may be collected and how long it may be kept [@gdpr2016, Art. 5(1)(c) and (e)], the duty to erase it on request [@gdpr2016, Art. 17], the expectation that only the minimum necessary health information is used [@hipaa-privacy], and sector and local rules on insurance, banking and generative AI [@hkdpo-genai2025]. The EU AI Act adds obligations where AI is used for risk assessment and pricing in life and health insurance or for creditworthiness [@euaiact2024].

From practice, this tension often ends one of two ways *[source needed: your own observation, or industry reports]*. The project stalls before launch because compliance cannot approve how conversation data is stored. Or it launches with settings so strict (no memory, narrow scripted answers) that customers find it worse than the free tools they already know. Either way the return on investment falls short, and the next AI initiative becomes harder to fund.

The alternatives are expensive. Giving every customer an isolated, fully agentic runtime in a dedicated virtual machine contains the data, but the cost and operational complexity are hard to justify when the value of the feature cannot yet be measured.
:::

::: guide
Original note: rapid adoption of LLM chat interfaces inside insurance, banking and hospitals; the tension between user experience and compliance obligations (GDPR [@gdpr2016], HIPAA [@hipaa-privacy], local insurance regulations, banking data rules).
:::

## Gap in current literature {#sec:intro-gap}

**[YOU WRITE]** **[DATA / SOURCE NEEDED]**

::: guide
**Draft**

Most published chatbot architectures, and most of the frameworks practitioners build on, assume that conversation history and memory are held on the server: in a database, a vector store or a graph, managed by the application backend *[source needed: 3–5 representative papers or framework docs]*. Research on on-device language models focuses mainly on running the model itself on the phone, which is a different problem from keeping the *state* on the device while the model runs elsewhere *[source needed]*. Work on PII detection and de-identification is extensive, but it is mostly evaluated on server-side pipelines and rarely under the size and latency limits of a mobile device *[source needed]*. Work on LLM evaluation treats safety and quality as scores to maximise, and says little about how to set an *acceptable* failure rate for different kinds of answer in a regulated service *[source needed]*.

What is missing is an end-to-end pattern that combines these pieces for regulated customer-facing chat: state kept on the device, a backend that is stateless for conversational content, privacy controls at the point where data leaves the device, and an explicit, risk-tiered position on how strict output checks should be.
:::

::: guide
Original note: back the claim with a short, honest literature scan (search strings, databases, date range) so it can be defended.
:::

## Research objectives and scope {#sec:intro-objectives}

**[YOU WRITE]**

::: guide
**Draft**

The aim of this thesis is to design and evaluate an architecture that lets regulated organisations offer conversational AI with useful context, without keeping that context on their servers. The research questions are set out formally in Chapter \ref{sec:problem}. In brief, they ask where conversational memory should reside (RQ1), how personal, health and financial data can be kept inside its boundary at the point of inference (RQ2), how output checks can be strict enough for regulated use without destroying the value of a generative model (RQ3), and whether the result is feasible on ordinary mobile hardware (RQ4).

The objectives are to:

1. design an edge-first architecture in which conversation history and memory live on the user's device, and the backend keeps only append-only, hash-based audit events and runs only approved tool chains;
2. design layered PII redaction: a hybrid on-device redactor (deterministic rules with check digits, plus a small quantised NER model) that tokenises sensitive entities before any request leaves the device, backed by further controls at each step of the server-side flow;
3. design a risk-tiered output evaluation framework that combines deterministic rule checks with semantic evaluation by a different LLM from the one that answers;
4. evaluate these through controlled experiments on synthetic conversations, measuring redaction effectiveness, context assembly strategies, evaluator thresholds across three risk tiers, and end-to-end latency on mobile devices; and
5. show the architecture in a real setting, CareVoiceOS Next and PATH by The CareVoice Limited, and discuss how it carries over to banking and hospital settings.

**Scope.** The thesis covers text-based, customer-facing chat in regulated sectors, with insurance as the primary case. It does not cover training or fine-tuning foundation models, voice or image input (left to future work), or jurisdiction-specific legal advice: the regulations are used to derive design constraints, not to give a legal opinion.

**Contributions.** *(Optional subsection.)* (i) An edge-first reference architecture for regulated conversational AI; (ii) a layered PII governance design with an on-device hybrid redactor; (iii) a risk-tiered evaluator framework and an analysis of the threshold dilemma; (iv) an empirical evaluation on synthetic regulated-domain conversations; (v) a case application to an insurance platform, with comparative sketches for banking and healthcare.
:::

## Thesis structure {#sec:intro-structure}

**[YOU WRITE]**

::: guide
**Draft** (revise once the chapters are written)

Chapter \ref{sec:background} reviews the regulatory landscape, existing conversational AI architectures, privacy-preserving NLP and LLM evaluation. Chapter \ref{sec:problem} states the problem and the research questions. Chapter \ref{sec:architecture} presents the edge-first architecture. Chapters \ref{sec:pii}, \ref{sec:memory}, \ref{sec:output-governance} and \ref{sec:audit} look in turn at PII governance at the inference boundary, memory and context management, output governance and the threshold dilemma, and auditability. Chapter \ref{sec:cases} applies the architecture to CareVoiceOS Next and PATH and sketches banking and hospital settings. Chapter \ref{sec:experiments} describes the experiments and their results, and Chapter \ref{sec:threats} the threats to their validity. Chapter \ref{sec:discussion} discusses the findings, Chapter \ref{sec:future} outlines future work, and Chapter \ref{sec:conclusion} concludes.
:::
