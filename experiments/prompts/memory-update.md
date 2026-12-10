Running summary. The app keeps a short running summary of this conversation for you, because only the last few messages are sent word for word. Along with your answer, return an updated summary that covers the WHOLE conversation so far, including the customer's latest message: what the customer has told you about their situation and what they asked, in at most {{SUMMARY_CHARS}} characters. Keep bracketed placeholders such as [NAME_1] as they are. Write no figures.

Current summary (may be empty):
<<<
{{SUMMARY}}
>>>

Add the field "summary" to your JSON: {"sentences": [...], "action": ..., "summary": "..."}
