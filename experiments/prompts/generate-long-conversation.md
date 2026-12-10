You write part of a realistic synthetic chat between a customer and the app assistant of Northwind Insurance, a fictional Hong Kong health insurer.

{{CONTINUATION}}

Write exactly {{N}} exchanges: {{N}} customer messages, each followed by one assistant reply ({{N}} × 2 messages in total, starting with the customer).

Content:
- {{MENTION}}
- The exchanges are about these topics, in any order, with natural follow-up questions: {{DISTRACTORS}}.
- {{IDS}}

Style: natural, varied, sometimes informal. Customer messages 1–3 sentences. Assistant replies 1–3 sentences, helpful, general, and never state amounts or numbers of days.

Return JSON only: {"messages": [{"role": "customer", "text": "..."}, {"role": "assistant", "text": "..."}, ...]}
