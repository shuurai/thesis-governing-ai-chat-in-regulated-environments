# Auditability and Compliance Evidence {#sec:audit}

**[YOU WRITE]**

::: guide
**Purpose of this chapter.** Resolve tension T4: show what happened without keeping the conversation. Requirement R6. Part of RQ1.
:::

## Separation of concerns {#sec:audit-separation}

**[YOU WRITE]**

::: guide
Two different stores for two different purposes:

- *Observability traces* (e.g. Langfuse [@langfuse]) for debugging and evaluation: masked payloads, short retention, engineering access.
- *Audit log* for compliance: append-only, no conversational content, long retention, restricted access.

Why mixing them fails either privacy (traces kept too long) or evidence (audit records that can be edited).
:::

## Audit event schema {#sec:audit-schema}

**[YOU WRITE]**

::: guide
Starting field list. Justify each field, and say what is deliberately *absent* (message text, tool results, memory):

| Field | Purpose |
|---|---|
| `trace_id` | Correlates the events of one turn |
| `actor_ref` | Pseudonymous reference to the customer |
| `timestamp` | When |
| `risk_tier` | Tier assigned to the request (Chapter \ref{sec:output-governance}) |
| `execution` | Answered, system action, model-executed tool, fallback, human handover |
| `tool_name` | Which approved tool or chain was called |
| `services_context_ref` | Which version of the customer services context was used, if any (never its text) |
| `input_hash`, `output_hash` | Proof of content without retaining it |
| `redaction_counts` | Entities redacted on the device and caught by the server-side scan (leak count) |
| `evaluator_verdicts` | Rule and judge outcomes, threshold applied |
| `policy_version`, `model_version` | Which rules, thresholds and models decided |
| `decision` | allow / deny / step-up |
| `human_approver_ref` | Present for human-reviewed actions |

*Open question to address:* a plain hash of a short value such as a policy number can be reversed by trying every possible value. Use a keyed hash (HMAC) with the key held separately, and say how the key is managed and rotated.
:::

## Demonstrating compliance to regulators {#sec:audit-regulators}

**[YOU WRITE]**

::: guide
Two claims to evidence together: "we did not retain conversation data" *and* "every inference and action is traceable". What a regulator would ask for, and how the audit log answers it. Map to the HKMA expectation of continuous monitoring [@hkma-genai2024] and the PCPD framework [@pcpd-ai2024].
:::

## Deletion and the audit trail {#sec:audit-deletion}

**[YOU WRITE]**

::: guide
- Device wipe removes conversation and memory; the backend keeps only audit events with no conversational content.
- The tension: erasure obligations vs. keeping evidence. Why keyed hashes and pseudonymous references allow the audit trail to outlive the conversation, and what still counts as personal data.
:::
