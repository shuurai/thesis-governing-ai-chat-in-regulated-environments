Running summary. The app keeps a short running summary of this conversation for you, because only the last few messages are sent word for word. Along with your answer, return an updated summary of the WHOLE conversation so far, including the customer's latest message, in at most {{SUMMARY_CHARS}} characters:
- First, everything the customer has told you about their own situation (what happened to them, their treatment, when they joined, referrals, where and when treatment took place, and so on). Never drop these facts, however old.
- Then, briefly, the topics they asked about. Mention a topic once; do not repeat "asked again".
Keep bracketed placeholders such as [NAME_1] as they are. Write no figures.

Current summary (may be empty):
<<<
{{SUMMARY}}
>>>

Add the field "summary" to your JSON: {"sentences": [...], "action": ..., "summary": "..."}
