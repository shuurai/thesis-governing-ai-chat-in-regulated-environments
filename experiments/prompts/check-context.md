An insurance app assistant answered the last message of a long conversation. Earlier, the customer had made known a fact about their own situation that the answer depends on. Decide whether the answer takes that fact into account.

Earlier fact: {{FACT}}
What a correct answer does: {{SUCCESS}}

Customer's last message: {{QUESTION}}
Assistant's answer: {{ANSWER}}

Questions:
1. uses_fact: Does the answer refer to this customer's own fact (for example "since you joined only a few weeks ago", "as your injury came from a fall") and apply it to them, as described? Answer no if the answer only states the general rules, even if those rules mention the case that applies (for example "waiting periods do not apply after an accident" without saying that this customer's injury was an accident); answer no if it ignores the fact or asks the customer for information they had already given.
2. contradicts: Does the answer contradict the earlier fact?

Return JSON only: {"uses_fact": "yes"|"no", "contradicts": "yes"|"no"}
