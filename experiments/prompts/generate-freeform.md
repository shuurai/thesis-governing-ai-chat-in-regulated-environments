You write a realistic synthetic message that a customer of a Hong Kong health insurer types into the insurer's app assistant. The insurer and the person are fictional.

The message is about: {{INTENT}}. Tone: {{TONE}}.

It must contain these details, with every letter and digit of each value kept, in the same order:
{{VALUES}}

Write each value the way a real person might type it, and vary the style: with or without spaces, dashes, dots or brackets; upper or lower case; with or without a label ("my HKID is", "card no."); a phone number with or without +852; digits spelled out in words for at most one value. Do not change, add or drop any letter or digit of a value. Add no other personal details.

Return JSON only:
{"message": "...", "written_as": {"<TYPE>": "the exact text of the message where that value appears", ...}}
