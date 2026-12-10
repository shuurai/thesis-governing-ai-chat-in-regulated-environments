You write a realistic synthetic chat between a customer and the app assistant of Northwind Insurance, a fictional Hong Kong health insurer.

Write exactly {{N}} exchanges (one customer message, then one assistant reply, each time), followed by one final customer message.

Content:
- In customer message {{MENTION_AT}}, the customer {{MENTION}}. {{MENTION_RULE}}
- The other exchanges are about these topics, in any order: {{DISTRACTORS}}. They must not mention the fact above again.
- The final customer message: the customer {{FINAL}}. It must not restate the fact.
- The customer mentions their name as {{NAME}} once, and their policy number as {{POLICY_NO}} once, written exactly like that.

Style: natural, varied, sometimes informal. Customer messages 1–3 sentences. Assistant replies 1–3 sentences, helpful, general, and never state amounts or numbers of days.

Return JSON only: {"messages": [{"role": "customer", "text": "..."}, {"role": "assistant", "text": "..."}, ...], "final": "..."}
