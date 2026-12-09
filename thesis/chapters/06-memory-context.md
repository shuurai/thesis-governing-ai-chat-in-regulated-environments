# Memory and Context Management {#sec:memory}

**[YOU WRITE]**

::: guide
**AI-assisted draft (2026-12-09), written from the author's Chapters 1–5. Rewrite each section in your own words, then delete these blocks.**

Three things to check as you rewrite:

1. *Design choices that are new here.* Chapters 3 and 4 say memory lives on the device but not how a memory item comes to exist. This draft proposes that nothing is remembered without the customer knowing (Section \ref{sec:memory-items}), and that memory items are treated as customer input, not as trusted context. Confirm or change both.
2. *Experiment B.* The draft reads "on-device facts" in H1 as the running summary plus memory items. Section \ref{sec:memory-context} states the four conditions precisely. Check that this is what you meant when the criteria were set; the pass criteria themselves are not touched.
3. *Status.* The sealed session context is built in the case product. Long-term memory on the device and the memory view are roadmap (Section \ref{sec:arch-case}).

**Draft: chapter opening**

This chapter sets out where an assistant's memory lives and how the context for each turn is put together. It addresses the design side of RQ1, tension T1 and requirements R1, R2 and R4. Section \ref{sec:memory-kinds} lists the kinds of state and where each is held. Section \ref{sec:memory-definition} defines memory and explains why it is personal data. Sections \ref{sec:memory-session} and \ref{sec:memory-items} describe the two forms memory takes on the device: the sealed session context, and long-term memory items. Section \ref{sec:memory-context} shows how a turn's context is assembled, and Section \ref{sec:memory-lifecycle} how memory is created, shown and erased. Section \ref{sec:memory-services} describes the customer services context, which is part of the design but outside its evaluation. Section \ref{sec:memory-cross-device} considers more than one device, and Section \ref{sec:memory-limits} states the limits. The design is tested in Experiment B (Section \ref{sec:exp-b}).
:::

## Kinds of state {#sec:memory-kinds}

**[YOU WRITE]**

::: guide
**Draft**

Section \ref{sec:problem-setting} divided the data around a conversation into the customer edge context, the customer services context and audit evidence. Table 6.1 lists every piece of state the design holds, in those terms.

| State | Context | Held | Readable by | Lifetime |
|---|---|---|---|---|
| Chat store | Edge | Device | The customer | Until *New chat*, expiry, sign-out or erasure |
| Token vault | Edge | Device | The device only | The same as the chat |
| Sealed session context | Edge | Device, sealed | The backend, during a turn | The same as the chat; bounded in size |
| Long-term memory items | Edge | Device | The customer | Until the customer deletes them, or erasure |
| Service records | Services | Backend business systems | The owning service | Each service's retention rules |
| Services context note | Services | Backend, sealed | The backend, during a turn | While approvals and consent hold |
| Turn records | Audit | Backend audit log | Auditors | The audit period |

Two distinctions organise the rest of the chapter.

The first is between **session** and **long-term** state. The chat, the vault and the sealed session context belong to one conversation and end with it. Memory items outlive a conversation and are the only edge state that does.

The second is between what the customer **can read** and what they cannot. The chat and the memory items are the customer's to read. The sealed session context is carried by the device but cannot be read or changed there, for the reason given in Section \ref{sec:memory-session}.

Nothing in the edge context is held on the backend (R1). Nothing moves from the edge context into the services context unless the customer does it explicitly through a service (P8).
:::

## What counts as memory {#sec:memory-definition}

**[YOU WRITE]**

::: guide
**Draft**

In this thesis, *memory* is anything the assistant carries from earlier in a conversation, or from an earlier conversation, into a later turn. It takes three forms: recent turns kept word for word, a running summary of the conversation so far, and short statements about the customer that are kept across conversations ("prefers short answers", "is training for a 10 km run in March").

It is tempting to treat the second and third as less sensitive than the conversation itself, because they are shorter and hold no transcript. The opposite is closer to the truth. A summary or an extracted fact is still about an identifiable person, so it is personal data, and the retention and erasure rules of Section \ref{sec:bg-regulation} apply to it in full. It is also harder to govern than the transcript in two ways. The customer did not write it: it is the system's reading of what they said, which may be wrong, and which they cannot check unless it is shown to them. And it is more concentrated: a list of facts about a person is closer to a profile than the conversation it came from.

This is why the design does not send summaries or facts to the backend for keeping "because they are small". Derived memory is edge context, and it stays on the device with the conversation it came from.
:::

## The sealed session context {#sec:memory-session}

**[YOU WRITE]**

::: guide
**Draft**

Within a conversation, the model needs to know what has just been said. The design supplies this through the sealed session context introduced in P1 (Section \ref{sec:arch-principles}).

*What it holds.* A fixed number of the most recent turns, and a running summary of everything before them. Both are in tokenised form: surrogates in place of identifiers, slots in place of exact values. The organisation sets the number of turns and the length of the summary; ten turns and a summary of about a thousand characters is a workable starting point. The organisation can also switch conversational context off, in which case each message is answered on its own.

*How it is kept current.* The summary is updated by the same model call that writes the answer, so memory costs no additional call. After the checks, the backend drops the oldest turn if the limit is reached, adds the new one, and seals the result.

*Why it is sealed.* The context is sealed by the backend with a key held for that customer, bound to the customer, the session and an expiry time, and handed to the device. The device returns it with the next message. The backend keeps no copy between turns. Three properties follow:

- **Stateless backend.** Between turns the only copy is on the device (R1).
- **Integrity.** The device cannot read or alter the context. A changed, expired or foreign context is refused and a new conversation begins. This closes an attack in which a forged earlier turn ("the assistant agreed to waive the excess") is used to steer the model. A context the device could edit would have to be treated as untrusted on every turn.
- **Erasure by key.** Destroying the customer's key makes every sealed context ever issued for them unreadable, wherever a copy may be (R2).

*Why it is bounded.* A context that kept everything would become, over months, a record of the customer's life held in one object. The fixed turn count and summary length prevent that. So does expiry: a conversation left idle beyond the organisation's limit ends, and the next message starts a new one.

*What the customer controls.* The customer cannot read the sealed context, but they can read the chat it was built from, and they can end it at any moment with *New chat*, which discards the chat, the vault and the sealed context together.
:::

## Long-term memory items {#sec:memory-items}

**[YOU WRITE]**

::: guide
**Draft**

Without anything kept between conversations, every chat starts from nothing and the assistant feels forgetful. Long-term memory answers this with a small set of **memory items**, held on the device.

*What an item is.* One short statement in the customer's own terms, with a category, how it came to be saved, and when it was created and last used. Examples: "prefers answers in Cantonese", "has two children on the policy", "asked to be reminded about the dental check-up benefit". An item is not a transcript and not a score.

*Nothing is remembered silently.* An item is created in one of two ways only. The customer asks ("remember that I am vegetarian"). Or the assistant proposes one, and the customer sees it at that moment and can undo it. There is no background process that reads conversations and infers facts. This rule is the design's answer to the problem raised in Section \ref{sec:bg-architectures}, that inferred memory is something the customer never wrote and cannot see: here, they always see it, at the time it is made.

*Categories.* The organisation chooses which categories may be remembered at all. Everyday preferences are a reasonable default. Health, financial and family circumstances are sensitive and stay off unless the organisation enables them and the customer agrees. An item the assistant proposes in a category that is switched off is not saved.

*The memory view.* The customer can open a list of everything remembered, and delete one item or all of them. This is what makes R2 real for long-term memory: what the assistant knows is no more than what the list shows, and the customer can remove any of it.

*Why correction is not required.* A memory item is a light tag on the conversation's context, not a record the customer is expected to maintain. Asking customers to curate what an assistant remembers turns a convenience into a chore, and few would do it. The design therefore asks only two things of the customer, both simple: they can see what is remembered, and they can erase it. A customer who finds an item wrong deletes it, and can state it again if they wish. Editing an item in place may be offered as a feature, but the design does not depend on it.

*Bounded.* The number of items is capped. When the cap is reached, the least recently used item is offered for removal, so the list does not grow into a biography.

*Trust.* Because the customer can read and edit memory items, the backend cannot treat them as fact. They are handled exactly like something the customer has just typed: they pass through the redactor on the device and the second pass on the server (Chapter \ref{sec:pii}), and they reach the model labelled as *what the customer has asked to be remembered*, never as something the assistant said or the organisation confirmed. An item cannot grant an entitlement or change an answer about cover; those come only from approved knowledge and business records.
:::

## Context assembly {#sec:memory-context}

**[YOU WRITE]**

::: guide
**Draft**

For each turn, the model receives a context assembled from both sides of the egress boundary. Table 6.2 lists the parts in the order they are put together.

| Part | Comes from | Bound | Trust |
|---|---|---|---|
| The customer's message | Device, tokenised | One message | Customer input |
| Relevant memory items | Device, tokenised | A capped number of short items | Customer input |
| Recent turns and running summary | Sealed session context | Fixed turn count and summary length | Integrity-protected |
| Customer services context | Backend | A short note | Built from approved service data |
| Approved knowledge passages | Backend | The best matches for the question | Approved by the organisation |
| Tool results, where a tool is called | Tool gateway | Declared fields only | Business records |

*What is left out.* The chat store is never sent: it is the customer's copy. The vault is never sent. Turns older than the recent window reach the model only through the summary.

*Which memory items are sent.* With a small, capped list, the simplest rule is to send them all. A more selective rule, matching items to the question by category or by similarity, saves tokens and limits exposure but risks leaving out the one that mattered. Which is better is an empirical question within Experiment B.

*Cost.* The assembled context has a fixed upper size, because every part is bounded. A design that sends the full history has no such bound: its cost and latency grow with every turn, and so does the amount of personal data sent on each call. Bounded context is therefore a privacy measure and a cost measure at once.

*The four strategies compared.* Experiment B tests H1 by comparing four ways of supplying context, all with the same redaction:

1. **Full history.** Every earlier turn is sent. This is the upper reference for usefulness, and what server-side memory designs approximate.
2. **Recent turns only.** The last turns, with no summary and no memory items.
3. **Device-held facts plus recent turns.** The last turns, the running summary and the memory items. This is the proposed design.
4. **No memory.** The message alone.

H1 holds if the third comes close to the first in task success at a fraction of its token cost (Section \ref{sec:rq-criteria}).
:::

## Lifecycle and customer control {#sec:memory-lifecycle}

**[YOU WRITE]**

::: guide
**Draft**

Table 6.3 shows what happens to each piece of edge state at each event.

| Event | Chat, vault, sealed session context | Memory items |
|---|---|---|
| *New chat* | Cleared | Kept |
| Conversation idle beyond the limit | Expires; the next message starts a new chat | Kept |
| Turn limit reached | The assistant offers a new chat | Kept |
| Customer deletes an item, or all items | Unchanged | Deleted |
| Sign-out | Cleared | Cleared from this device |
| Consent to the assistant withdrawn | Cleared | Cleared |
| Erasure request | Cleared; the customer's key is destroyed | Cleared |
| App removed, or device lost | Gone with the device | Gone with the device |

*Erasure.* An erasure request has a precise meaning in this design [@pdpo; @gdpr2016, Art. 17]. The device clears the chat store, the vault, the sealed context and the memory items. The backend destroys the customer's key, so that any sealed context that survives anywhere, in a backup of the device for example, can never be opened. The backend holds no conversational content to delete. What remains is the audit record, which contains hashes and identifiers but no conversation; Chapter \ref{sec:audit} deals with it.

*Backups.* A phone's operating system may copy an app's data to the customer's cloud account. That would move edge context off the device without anyone choosing it. The design excludes the chat store, the vault and the memory store from operating-system backup, and keeps the keys that protect them in device-only storage that is not transferred to a new device.

*A lost or replaced device.* The customer loses their chat history and memory items. This is a real cost of keeping memory on the device, and the design accepts it: the alternative is a server-side copy, which is what R1 rules out. What the customer does not lose is anything that matters to their cover. Policies, claims and saved preferences are service records, and they are still there.

*A shared device.* Edge state belongs to the signed-in customer. Signing out clears it, so the next person to sign in on the same device starts empty.
:::

## The customer services context {#sec:memory-services}

**[YOU WRITE]**

::: guide
**Draft**

The edge context holds what the customer has told the assistant. It does not hold what the organisation's services already know: which products the customer has, what they have used, which preferences they have saved in the app. A useful assistant needs some of that too. The design supplies it through the customer services context, under requirement R10. This thesis describes it and does not evaluate it (Section \ref{sec:problem-scope}).

*What reaches the model.* A short note about the customer, a few sentences long, written ahead of time and not during the turn. It is built only from items of service data that the organisation's data governance has approved for AI use, within the data class each service has declared, and only while the customer's consent holds. It carries no identifiers and no exact values.

*How it is kept right.* The note is rebuilt when any item it was built from changes, and after a fixed period in any case. It is discarded when no approved item remains, when consent is withdrawn, and on erasure. Each turn record notes which version was used, never its text (Chapter \ref{sec:audit}).

*How it differs from memory.* The note is derived from records the organisation already holds under its own rules, not from conversation. Nothing the customer says to the assistant flows into it. That is the bridge rule of P8, and it is what allows the two contexts to be governed separately: one by the customer on their device, the other by the organisation's existing data governance.
:::

## More than one device {#sec:memory-cross-device}

**[YOU WRITE]**

::: guide
**Draft**

Each device has its own edge context. A customer who uses a phone and a tablet has two chats and two sets of memory items, and neither knows about the other.

The design's answer is the bridge of P8. If something should follow the customer everywhere, the customer saves it as a preference in a service. It is then a service record: held by the organisation under its usual rules, visible and editable in the app's settings, and available on every device through the services context. The step is explicit, and the customer takes it knowingly.

Synchronising the edge context itself between devices is possible without giving the backend a readable copy, if it is encrypted with a key that only the customer's devices hold. The backend would then store data it cannot open. This adds key management and recovery problems that are outside the scope of this thesis, and it is left to future work (Chapter \ref{sec:future}).
:::

## Limitations {#sec:memory-limits}

**[YOU WRITE]**

::: guide
**Draft**

*The backend sees the context during a turn.* Keeping nothing between turns is not the same as seeing nothing. On each turn the backend opens the sealed context and reads the tokenised recent turns and summary. R1 is a statement about retention, and the trust assumption of Section \ref{sec:problem-scope} still applies during the turn.

*Bounded memory forgets.* Detail from early in a long conversation survives only as far as the summary preserves it. Experiment B measures what that costs.

*The summary can be wrong.* It is written by the model, and the customer cannot read it. Its influence is limited by its size, by the checks on every answer (Chapter \ref{sec:output-governance}), and by the fact that it cannot supply figures, which come only as slots.

*The summary itself is not shown.* R2 asks that the customer can see and erase what the assistant remembers. For the session, what is remembered is derived entirely from the chat the customer can read, and it is erased with that chat. The running summary inside the sealed context is a working copy of that chat and is not shown separately. Showing it would require either trusting the device with it or keeping a second, readable copy.

*Memory is lost with the device.* Section \ref{sec:memory-lifecycle} argues this is acceptable. Some customers will not agree.

*Customer-visible memory is not complete transparency.* The memory view shows the items. It does not show the services context note, which is governed, and disclosed, through the organisation's existing data-rights process.
:::
