# Introduction {#sec:intro}

The author (Shane, Fan Di) have worked in a government department in Australia, a
global insurer in Hong Kong and have engaged many MNC firms from a variety of
industries while acting as technology director roles in consulting and an
insurance oriented fintech startup.

Digital customer engagement has always been the most sought topic yet weakly
value perceived due to data, security and regulatory boundaries. A customer
opens their insurer's app and asks whether a physiotherapy session is covered,
then two messages later asks how much of the limit is left. To answer well, the
assistant has to remember the first question, know which policy the customer
holds and keep track of what it has already said. In most industries that memory
is an engineering detail. In insurance, banking and healthcare it is regulated
personal data, and keeping it on a server, sending the message to a LLM through
its outer inference API, brings obligations on retention, erasure, audit and in
the AI jargon - explainability that many organisations are not prepared to take
on for a new and unproven feature.

This thesis asks whether that trade-off can be scaled in a managed manner. It
argues that conversational memory can stay on the customer's own device (aka. on
edge), that the backend can remain stateless for conversational content, but
stateful for approved content, while still being fully auditable, and that
output checks can be calibrated to the risk of each kind of answer rather than
set to a single test result pass rate. The thesis proposes this as an edge-first
architecture, tests parts of this solution design through controlled
experiments.

The architecture is applied to various solutions by the author in his
professional work. Please note that while the key principles tested in this
thesis is intended as point of reference applicable to any company under
regulatory scrutiny like retail banking, asset management and others, the
initial foot prints, samples and experiments detailed in this thesis are founded
primarily on insurance scenarios.

This chapter sets out the motivation (Section \ref{sec:intro-motivation}), the
gap in existing work (Section \ref{sec:intro-gap}), the research objectives and
scope (Section \ref{sec:intro-objectives}) and the structure of the thesis
(Section \ref{sec:intro-structure}).

## Motivation {#sec:intro-motivation}

Enterprises in insurance, retail banking and healthcare are under pressure to
show what large language models (LLMs) can achieve for their customers. The
visible experience is usually a chat bot like UI/UX embedded in an existing
customer-facing app. For insurance as an example, it can be a concierge that
answers policy questions, explains a bill or helps with appointment booking.
These projects tend to run under broad strategic mandates such as "GenAI",
"chatbot" or "agentic AI", and they are judged against the general-purpose
assistants, or rule based FAQs that customers already use every day. Internal
adoption of AI on operational and actuarial needs such as underwriting is
outside the scope of this discussion.

Such projects trying to adopt LLM, will run into an architectural friction from
day one due to data governance, security converns and human safety controls. A
chat assistant only becomes useful when it is able to remember: what the
customer said three turns ago; which policy they hold; what they asked last
week. Additionally, because of generally available AI chat agents available on
the market, general chit chats raises the bar and bare minimal perceived value
with user intents like the following but not limited to: _how are you?_; _what
day is today?_; _what can I eat tonight?_; _how much saving do I have left?_.
Very often, these context is built from the customer's own information provided
by the holding medium (mobile app, customer website, portals). In regulated
sectors such as Insurance, Financial and Health, regulatory policies from GDPR,
HIPAA, restrict exactly these simple intents:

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
evaluation and access controls required around that path. Industry surveys
describe the same brake. In May and June 2024, 55% of 2,770 leaders told
Deloitte that their organisation had avoided certain generative AI use cases
because of data issues, and the concerns they rated highest were putting
sensitive customer data into a model, privacy and security
[@deloitte-genai-q3-2024]. EIOPA heard the same from 347 European insurers later
in 2025: data privacy, security and regulatory compliance, including the GDPR
and the AI Act, were the barriers most often said to slow adoption, and
undertakings described a step-by-step rollout that keeps customer-facing uses
back at the early stage, or keeps a person checking the output
[@eiopa-genai2026]. Or it launches with settings so strict (no memory, narrow
scripted answers) that customers find it worse than the free tools they already
know. The customer side of that complaint is measured, even where the studies do
not attribute it to a compliance setting. In a November 2022 study of 1,554
people who had recently used a sales or support chatbot, 63% said it had no
context from earlier interactions and 66% said their question was outside what
it could handle [@forrester-cyara2023]. By 2026 the comparison was with
general-purpose tools: Gartner found customers about three times as likely to
take a service issue to a third-party generative AI tool as to the company's own
chatbot, while use of company chatbots had barely changed since 2022
[@gartner-css2026]. Either way the return on investment falls short, and the
next AI initiative becomes harder to fund. In a separate 2026 survey, only 24%
of service and support leaders reported a positive financial return across their
AI use cases [@gartner-css2026]. Between Deloitte's first and third waves of
2024, the share of senior executives who still called their interest in
generative AI high or very high fell by 11 percentage points, and the firm noted
that interest can fade when early work does not pay off as soon as boards expect
[@deloitte-genai-q3-2024].

Some alternative solution approaches, are too expensive to be viable. For
example, it is possible to give every customer an isolated, fully agentic
runtime in a dedicated virtual machine with its own segregated data source,
containing the customer's data, model control and processing priviledges, but
the cost and operational complexity are hard to justify when today the value of
the feature cannot yet be measured.

## Gap in current literature {#sec:intro-gap}

Most published chatbot architectures, and most of the frameworks practitioners
build on variations of RAG, require that conversation history and context memory
to be held on the server: in a database or graph or vector store, managed by the
application backend. Example frameworks include _LangChain, Pinecone,
LlamaIndex, RAGFlow, etc_. Research on on-device language models focuses mainly
on running the model itself on the phone, which is a different problem from
keeping the _state_ on the device while the model runs elsewhere. _EworkOS_
[https://github.com/MisaZhu/ewokos] is an example of a microkernal os for edge
computing and AI.

Work on PII detection and de-identification is extensive, but it is mostly
evaluated on server-side pipelines and rarely under the size and latency limits
of a mobile device. Work on LLM evaluation treats safety and quality as scores
to maximise, and says little about how to set an _acceptable_ failure rate for
different kinds of answer in a regulated service. Popular NER models and
approaches are DeBERTa and BERT variants and what is discussed in this thesis,
specialized lightweight PII NER models that are available on hugging face such
as:

i. [https://huggingface.co/AI-Enthusiast11/pii-entity-extractor] ii. newmean-ai
pii-small: about 15 MB, 54 languages, Apache-2.0 licence. The plan's first
choice. iii. Desert Ant Labs redact: EU languages only, needs a commercial
licence at scale. Rampart: small, European languages only. iv. OpenMed:
clinical, mostly English. v. GLiNER and Presidio: too heavy for a phone; gateway
or offline testing only.

While there are tools and libraries available for parts of the problem
solutions, and by relying on having the customer user to agree on consents so to
get around e.g. GDPR Article 5, what is missing is an end-to-end pattern that
combines available technologies together to achieve compliancy in a
customer-facing chat solution natively. The discussed gap of solutions today is
to find a realistic solution that clearly defines and processes regulatorily
required states and data before leaving the device; ensure the backend
counterpart and LLM, is a processor only, hence stateless for conversational
content; adding redaction strategy layers using NER based PII redaction tools to
strip any data (such as conversational history) of sensitive values before it
leaves the device; and finally adding an explicit, risk-tiered position on how
strict output checks should be.

Sources:

i.
https://casrai.org/news/gao-spotlight-ai-chatbots-mental-health-regulatory-gaps-2026
ii.
https://www.mailspec.com/resources/gdpr-compliant-live-chat-navigating-compliance-with-ease
iii.
https://basilai.app/articles/2026-01-06-ai-chatbot-memory-features-expose-sensitive-conversations-enterprise-security-risk.html
iv. https://usercentrics.com/knowledge-hub/gdpr-data-retention/ v.
https://vistainfosec.com/blog/gdpr-data-retention-how-long-to-store-customer-data/

## Research objectives and scope {#sec:intro-objectives}

The aim of this thesis is to design and evaluate an architecture that lets
regulated organisations offer natural conversational AI with useful context,
without keeping that context on their servers and without processing data with
critical personal data (PII/PHI) including but not limited to policy number,
IBAN, credit card, SWIFT code, passport, date of birth, driver license, NHS
number, national ID numbers. The research questions are set out formally in
Chapter \ref{sec:problem}. In brief, they ask where conversational memory should
reside (RQ1), how personal, health and financial data can be kept inside its
boundary at the point of inference (RQ2), how output checks can be strict enough
for regulated use without destroying the value of a generative model (RQ3), and
whether the result is feasible on ordinary mobile hardware (RQ4).

The objectives are to:

i. design an edge-first architecture in which conversation history and memory
live on the user's device, and the backend keeps only append-only, hash-based
audit events and runs only approved tool chains; ii. design layered PII
redaction: a hybrid on-device redactor (deterministic rules with checks, plus a
small quantised NER model) that tokenises sensitive string tokens before any
request leaves the device, backed by further controls at each step of the
server-side flow; iii. design a risk-tiered output evaluation framework that
combines deterministic rule checks with semantic evaluation by a different LLM
from the one that answers; iv. evaluate these through controlled experiments on
synthetic conversations, measuring redaction effectiveness, context assembly
strategies, evaluator thresholds across three risk tiers, and end-to-end latency
on mobile devices v. show the architecture in a real setting, CareVoiceOS Next
and PATH by The CareVoice Limited, and discuss how it maybe able to carry over
to retail banking and other healthcare settings.

**Scope.** The thesis covers text-based (limited image input to text),
customer-facing chat in regulated sectors, with insurance as the primary case.
It does not cover training or fine-tuning foundation models, voice input (left
to future work), or jurisdiction-specific legal advice: the regulations are used
to derive design constraints, not to give a legal, financial or medical opinion.
The experiments are run in English and in the other languages that the chosen
on-device detection models support natively; training such a model for a
particular language is out of scope.

**Two kinds of context.** An assistant can draw on two kinds of context about a
customer, and this thesis treats them differently (Section
\ref{sec:problem-setting}):

- The **customer edge context** is what the customer says to the assistant and
  what is derived from it: the conversation, its summary and remembered facts.
  It is kept on the customer's device. It is the subject of this thesis and of
  all its experiments.
- The **customer services context** is what the organisation's services already
  hold about the customer, such as policies, claims and saved preferences, and
  any context built from that data. It is kept on the backend under the
  organisation's existing data governance. It is described as part of the
  design, because a working assistant needs it, but it is not evaluated here.

**Reference design.** The thesis is written as a reference design, with
CareVoiceOS Next as its first implementation.

**Contributions.** _(Optional subsection.)_ (i) An edge-first reference
architecture for regulated conversational AI; (ii) a layered PII governance
design with an on-device hybrid redactor; (iii) a risk-tiered evaluator
framework and an analysis of the threshold dilemma; (iv) an empirical evaluation
on synthetic regulated-domain conversations; (v) a case application to an
insurance platform, with comparative sketches for retail banking and healthcare.

## Thesis structure {#sec:intro-structure}

::: guide **Draft** (revise once the chapters are written)

Chapter \ref{sec:background} reviews the regulatory landscape, existing
conversational AI architectures, privacy-preserving NLP and LLM evaluation.
Chapter \ref{sec:problem} states the problem and the research questions. Chapter
\ref{sec:architecture} presents the edge-first architecture. Chapters
\ref{sec:pii}, \ref{sec:memory}, \ref{sec:output-governance} and \ref{sec:audit}
look in turn at PII governance at the inference boundary, memory and context
management, output governance and the threshold dilemma, and auditability.
Chapter \ref{sec:cases} applies the architecture to CareVoiceOS Next and PATH
and sketches banking and hospital settings. Chapter \ref{sec:experiments}
describes the experiments and their results, and Chapter \ref{sec:threats} the
threats to their validity. Chapter \ref{sec:discussion} discusses the findings,
Chapter \ref{sec:future} outlines future work, and Chapter \ref{sec:conclusion}
concludes. :::
