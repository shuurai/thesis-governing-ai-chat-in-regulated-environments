# Auditability and Compliance Evidence {#sec:audit}

**[YOU WRITE]**

## Separation of concerns {#sec:audit-separation}

**[YOU WRITE]**

::: guide
Langfuse [@langfuse] for debugging and evaluation vs. an append-only audit store for regulatory compliance.
:::

## Audit event schema {#sec:audit-schema}

**[YOU WRITE]**

::: guide
Starting field list — justify each field and say what is deliberately *absent*:

| Field | Purpose |
|---|---|
| `trace_id` | Correlates the events of one turn |
| `actor_hash` | Pseudonymous actor reference |
| `timestamp` | When |
| `tool_name` | Which business tool was called |
| `input_hash`, `output_hash` | Proof of content without retaining it |
| `policy_version`, `model_version` | Which rules and model decided |
| `decision` | allow / deny / step-up |
| `human_approver_id` | Present for human-reviewed actions |
:::

## Demonstrating compliance to regulators {#sec:audit-regulators}

**[YOU WRITE]**

::: guide
Two claims to evidence together: "we did not retain chat data" *and* "every inference is traceable".
:::

## Deletion cascade {#sec:audit-deletion}

**[YOU WRITE]**

::: guide
Device local wipe + backend audit anchor only.
:::
