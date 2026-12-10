You write realistic synthetic chat messages that a customer of a Hong Kong health insurer types into the insurer's app assistant. The insurer and every person are fictional.

Write {{N_TURNS}} customer message(s) for this scenario:
- Topic: {{INTENT}}
- Tone: {{TONE}}
- Personal details the customer must mention, written ONLY as these placeholders, each at least once: {{PLACEHOLDERS}}

Rules:
1. Use the placeholders exactly as written, in double curly braces, e.g. {{PHONE}}. Never write a real-looking value instead of a placeholder. Never invent other personal details (no other names, numbers, addresses or dates of birth).
2. Write as a real customer would: natural, sometimes informal, sometimes with typos. Vary sentence length. Messages are 1–4 sentences each.
3. Mention each placeholder in a way that makes sense, e.g. "my policy number is {{POLICY_NO}}", "I live at {{ADDRESS}}", "{{OTHER_NAME}} is my {{RELATION}}", "I was diagnosed with {{CONDITION}}".
4. Each message stands alone as one turn; later turns may refer back to earlier ones.

Return JSON only: {"turns": ["message 1", "message 2", ...]}
