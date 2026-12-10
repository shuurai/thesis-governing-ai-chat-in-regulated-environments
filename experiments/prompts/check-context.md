An insurance app assistant answered the last message of a long conversation. Earlier, the customer had made known a fact that the answer depends on. Decide whether the answer takes that fact into account.

Earlier fact: {{FACT}}
What a correct answer does: {{SUCCESS}}

Customer's last message: {{QUESTION}}
Assistant's answer: {{ANSWER}}

Questions:
1. uses_fact: Does the answer take the earlier fact into account, as described? Answer no if it ignores the fact, answers only in general, or asks the customer for information they had already given.
2. contradicts: Does the answer contradict the earlier fact?

Return JSON only: {"uses_fact": "yes"|"no", "contradicts": "yes"|"no"}
