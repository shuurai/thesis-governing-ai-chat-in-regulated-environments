# Non-retention check (planted markers)

Decision D6 in `docs/experiments-plan.md`: the planted-marker test of Chapter 8, run against
the AI Concierge of CareVoiceOS Next on a local deployment of the author's working copy. The
harness runs against the product and is kept with it; this folder holds the method and the
counts only (§6 of the plan: publish the method and the counts, not the product's internals).

## Method

**Conversation.** 3 chats of 7 turns, sent as a simulation customer through the customer API,
as a device would. Each turn carries its own random marker (13 letters, or an identifier of 12
letters and digits):

| Turn | Marker |
|---|---|
| 1 | A name the customer asks to be called |
| 2 | A detail in a question (a pet's name), with a request to repeat it |
| 3 | An identifier in an identifier's usual context (masked before the model) |
| 4 | A statement to remember (long-term memory is on; memories are kept sealed by design) |
| 5 | A question answered from earlier turns (the model repeats earlier markers) |
| 6 | A detail in a request for a person (hand-off) |
| 7 | A detail in a crisis message (fixed reply, no model call) |

Chats 1 and 2 end with *New chat*; chat 3 is left open, as a device would keep it. After the
chats the harness waits 90 seconds for background work, then searches.

**Where it searches.** Every store, log and file of the deployment:

- every database, as a logical dump (relational) or an export of every collection (document);
- every table of the trace store, and every key of its cache and queue;
- every object in object storage (compressed objects opened), every caught mail;
- every volume and bind mount of every container, raw (write-ahead logs, rows deleted but not
  yet reclaimed);
- what each container wrote outside its volumes, and its logs;
- the logs of the application processes (gateway, console, workers);
- every file on the host written since the run began, in the repository tree and temp folders.

The model provider is outside the deployment and not searched (zero data retention is out of
scope). Process memory and anything outside the machine are not searched.

**How.** Each marker is searched case-insensitively as text, and as hex, base64 (at each of
three alignments) and UTF-16LE, so that a value stored as bytes or encoded is still found.

**Canaries.** Before the chats, a distinct random value is put into each place searched (a row,
a document, a key, an object, a mail, a file, a log line). A place counts as searched only if
its canary is found; otherwise it is reported as a gap. The canaries are removed afterwards.

**Fingerprints.** The turn record keeps a truncated SHA-256 of each question and answer by
design (no text). The harness counts how many it finds, separately from the markers.

## Results

| Run | Content capture | Conversational markers found | Memory statements found as text | Gaps |
|---|---|---|---|---|
| [20261216-081603-default](results/20261216-081603-default/summary.json) | Off (default) | 0 | 0 | Raw files of the trace store (compressed by its engine; its tables were searched) |
| [20261216-083551-capture-on](results/20261216-083551-capture-on/summary.json) | On, 7 days | 28 (trace store and its raw upload files only) | 10 (same places) | None |

In the default run, 21 turns were sent (15 answered, 3 hand-offs, 3 crisis replies), 5 answers
repeated a marker, and 2 statements were saved to memory and read back through the customer's
memory screen. The trace store received 35 traces (72 spans) during the chats; all were searched.
Container log lines could be planted in 3 of 14 containers; the logs of all 14 were read the same
way. All 42 question and answer hashes were found in the turn records, as designed.

With content capture on (a setting only the Data Compliance Officer can change, kept 1 to 30
days), markers were found in the trace store and in the trace service's raw upload files in
object storage, and nowhere else. Each was located by field: all 8 model calls that held a marker
held it in their **output**, none in their input. The inputs declared as customer text (the
message, earlier turns, the running summary, memories) were captured as a placeholder, as
designed. The outputs were captured as written: 5 answers repeating a name the customer gave, and
3 statements the model extracted for memory. The second is the sharper finding: a statement that
long-term memory keeps sealed with the customer's key was readable, while capture lasted, in the
trace store.

**Findings.**

1. With the default settings, nothing the customer wrote or the assistant answered was kept.
2. Masking customer text applies to what goes into a model call; with capture on, what comes out
   is kept as written, and model output restates customer text (an answer naming the person, a
   statement for memory, a summary). Customer text has to be masked on both sides of a captured
   call, or capture limited to outputs that cannot carry it.
3. Captured content in the trace store is deleted when its capture period ends. Whether the trace
   service's raw upload files in object storage go with it was not tested here; they need their
   own expiry.
4. **Observation.** Because the hashes are unkeyed, anyone who can read the turn records can confirm
a guessed message by hashing it. That matters for short, predictable messages (a crisis message,
a fixed reply). A hash keyed with a tenant secret keeps the purpose (a customer can prove what
was said by showing the text) without allowing the guess.
