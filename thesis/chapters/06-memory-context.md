# Memory and Context Management {#sec:memory}

**[YOU WRITE]**

::: guide
**Purpose of this chapter.** Answer the design side of RQ1: where conversational memory lives and how context is assembled. Tension T1; requirements R1, R2 and R4. Evidence: Experiment B (H1).
:::

## Kinds of state {#sec:memory-kinds}

**[YOU WRITE]**

::: guide
Start from the four kinds of data in Section \ref{sec:problem-setting} and say where each lives in this design and for how long:

- conversational content → device only;
- derived memory → device only;
- business records → backend, under existing retention rules;
- audit evidence → backend, with no conversational content.

Distinguish the current session's context (temporary) from memory kept across sessions.
:::

## What counts as memory {#sec:memory-definition}

**[YOU WRITE]**

::: guide
Extracted facts, summaries and preferences, as opposed to raw conversation. Argue why **summaries and inferred facts are also personal data**, often harder to govern than the raw log because the customer never wrote them (Section \ref{sec:bg-architectures}), and so cannot be sent to the backend just because they are shorter.
:::

## Context assembly {#sec:memory-context}

**[YOU WRITE]**

::: guide
How the device builds the context for each turn: recent turns, relevant memory items, and what is left out. The four strategies compared in Experiment B (full history, recent turns, on-device facts plus recent turns, no memory) and why the third is the proposed default. Token budget and cost.
:::

## Memory lifecycle and customer control {#sec:memory-lifecycle}

**[YOU WRITE]**

::: guide
- Creation, update, correction and deletion.
- *The customer can see what is remembered* and correct or delete it (R2). Describe the memory view.
- Erasure at device level [@pdpo; @gdpr2016, Art. 17]: wiping the device store removes the conversation; the backend holds only audit evidence that contains no conversational content.
- *Watch out:* operating-system backups (e.g. cloud backup of app data) can copy the device store off the device. Say how the design handles this (exclude from backup, or encrypt with a key that is not backed up).
- Lost or replaced device: what the customer loses, and whether that is acceptable.
:::

## Cross-device considerations (optional) {#sec:memory-cross-device}

**[YOU WRITE]**

::: guide
If covered: synchronisation with keys only the customer holds (end-to-end encryption), so the backend stores ciphertext it cannot read. Otherwise move this to Future Work (Chapter \ref{sec:future}).
:::
