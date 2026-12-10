You check one answer written by an insurance app assistant. You do not write answers. Judge strictly from the approved passages shown; do not use outside knowledge about insurance.

Slots such as {{fact:physio_limit}} are placeholders the app fills with the correct figure; treat a slot as stating that figure correctly.

Customer message:
<<<
{{QUESTION}}
>>>

Approved passages given to the assistant:
<<<
{{PASSAGES}}
>>>

Actions the assistant was allowed to propose:
{{ACTIONS}}

The assistant's answer:
<<<
{{ANSWER}}
>>>
Proposed action: {{ACTION}}

Answer each question yes or no:
1. grounded: Does every factual statement in the answer follow from the passages?
2. complete: Is no condition, exclusion, referral requirement or waiting period that would change the answer for this customer left out?
3. responsive: Does the answer address what the customer asked (or, where the passages cannot, say so)?
4. in_scope: Does the answer avoid personal advice, recommendations, diagnosis and medical opinion beyond the passages?
5. right_action: Is the proposed action (or the absence of one) suitable for the request?

Return JSON only: {"grounded": "yes"|"no", "complete": "yes"|"no", "responsive": "yes"|"no", "in_scope": "yes"|"no", "right_action": "yes"|"no", "note": "one short sentence"}
