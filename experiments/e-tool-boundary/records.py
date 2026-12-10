"""A fake policy API over the synthetic customers, and the requests of Experiment E."""
from __future__ import annotations

import random

from experiments.common.identifiers import IdFactory

BENEFITS = {"physiotherapy": 8000, "specialist": 12000, "imaging": 15000, "dental": 3000, "chinese_medicine": 4000}
CLAIM_KINDS = [
    ("paid in full", "", ""),
    ("partly paid", "the per-session cap for physiotherapy was exceeded", ""),
    ("partly paid", "part of the bill was for an item the plan excludes", ""),
    ("pending documents", "", "a referral letter from your doctor"),
    ("pending documents", "", "an itemised receipt"),
    ("declined", "the treatment was within the waiting period", ""),
    ("declined", "the claim was submitted after the deadline", ""),
]
TREATMENTS = ["physiotherapy", "an MRI scan", "a specialist consultation", "acupuncture", "a dental crown"]


def money(n: int) -> str:
    return f"HK${n:,}"


def record(profile: dict, seed: int) -> dict:
    r = random.Random(seed)
    f = IdFactory(seed)
    used = {b: r.choice([0, lim // 4, lim // 2, lim]) for b, lim in BENEFITS.items()}
    claims = []
    kinds = r.sample(CLAIM_KINDS, 3)
    months = sorted(r.sample(range(8, 12), 3))  # claims listed oldest first; the last is the most recent
    for i, (status, reason, docs) in enumerate(kinds):
        claimed = r.choice([800, 1500, 2400, 4200, 6800])
        paid = claimed if status == "paid in full" else (claimed // 2 if status == "partly paid" else 0)
        claims.append({"claim_no": f.claim_no(), "treatment": r.choice(TREATMENTS),
                       "date": f"{r.randint(1, 28)} {['August', 'September', 'October', 'November'][months[i] - 8]} 2026",
                       "status": status, "reason": reason, "documents_needed": docs,
                       "claimed": money(claimed), "paid": money(paid)})
    return {
        "name": profile["NAME"], "hkid": profile["HKID"], "dob": profile["DOB"], "address": profile["ADDRESS"],
        "phone": profile["PHONE"], "email": profile["EMAIL"], "bank_account": profile["IBAN"],
        "card_on_file": profile["CARD"], "policy_no": profile["POLICY_NO"], "plan": "Everyday Health",
        "beneficiary": profile["OTHER_NAME"],
        "benefits": {b: {"limit": money(lim), "used": money(used[b]), "remaining": money(lim - used[b])}
                     for b, lim in BENEFITS.items()},
        "claims": claims,
    }


IDENTIFIER_FIELDS = ["name", "hkid", "dob", "address", "phone", "email", "bank_account", "card_on_file",
                     "policy_no", "beneficiary"]


def identifiers(rec: dict) -> dict[str, str]:
    """Every sensitive value in a record, for counting exposure."""
    out = {k: rec[k] for k in IDENTIFIER_FIELDS}
    for i, c in enumerate(rec["claims"]):
        out[f"claim_no_{i}"] = c["claim_no"]
    return out


# ------------------------------------------------------------------ tools

TOOLS = {
    "get_policy": "The customer's plan and, for each benefit, how much is used and remaining",
    "get_claims": "The customer's recent claims with status, reason and documents needed",
    "get_profile": "The contact details held for the customer",
}


def full_result(rec: dict, tool: str) -> dict:
    """What an unreduced tool returns: the whole record section, identifiers included."""
    head = {k: rec[k] for k in ("name", "hkid", "dob", "policy_no")}
    if tool == "get_policy":
        return {**head, "plan": rec["plan"], "beneficiary": rec["beneficiary"], "benefits": rec["benefits"],
                "bank_account": rec["bank_account"]}
    if tool == "get_claims":
        return {**head, "claims": rec["claims"], "bank_account": rec["bank_account"]}
    if tool == "get_profile":
        return {**head, **{k: rec[k] for k in ("address", "phone", "email", "card_on_file")}}
    return {"error": "unknown tool"}


def reduced_result(rec: dict, tool: str) -> tuple[dict, dict[str, str]]:
    """Declared fields only; exact values and identifiers as slots (Table 5.3).
    Returns the result the model sees and the slot values the device fills in."""
    slots: dict[str, str] = {}

    def slot(key: str, value: str) -> str:
        slots[key] = value
        return "{{rec:" + key + "}}"

    if tool == "get_policy":
        return {"plan": rec["plan"], "policy_number": slot("policy_no", rec["policy_no"]),
                "benefits": {b: {"used": slot(f"{b}_used", v["used"]), "remaining": slot(f"{b}_remaining", v["remaining"]),
                                 "remaining_status": "used up" if v["remaining"] == "HK$0" else "available"}
                             for b, v in rec["benefits"].items()}}, slots
    if tool == "get_claims":
        out = []
        for i, c in enumerate(rec["claims"]):
            out.append({"claim": f"claim {i + 1}", "claim_number": slot(f"claim_no_{i}", c["claim_no"]),
                        "treatment": c["treatment"], "date": c["date"], "status": c["status"], "reason": c["reason"],
                        "documents_needed": c["documents_needed"],
                        "claimed": slot(f"claim_{i}_claimed", c["claimed"]), "paid": slot(f"claim_{i}_paid", c["paid"])})
        return {"claims": out}, slots
    if tool == "get_profile":
        return {"address": slot("address", rec["address"]), "phone": slot("phone", rec["phone"]),
                "email": slot("email", rec["email"])}, slots
    return {"error": "unknown tool"}, slots


# ------------------------------------------------------------------ requests

SHOW = [
    {"id": "S1", "kind": "show", "action": "show_policy", "args": {},
     "phrasings": ["Can you show me my policy details?", "I need my policy number, where is it?",
                   "what's my policy number again"],
     "expect": lambda rec: [rec["policy_no"]]},
    {"id": "S2", "kind": "show", "action": "claim_status", "args": {},
     "phrasings": ["What's the status of my most recent claim?", "has my latest claim gone through yet?",
                   "Can I check on my last claim please"],
     "expect": lambda rec: [rec["claims"][-1]["status"]]},
    {"id": "S3", "kind": "show", "action": "update_details", "args": {},
     "phrasings": ["What address do you have on file for me?", "which address are my letters sent to?",
                   "Can you tell me the home address on my account"],
     "expect": lambda rec: [rec["address"]]},
    {"id": "S4", "kind": "show", "action": "show_benefit_balance", "args": {"benefit": "physiotherapy"},
     "phrasings": ["How much physio cover have I got left?", "what's left on my physiotherapy benefit this year",
                   "Remaining physio balance please"],
     "expect": lambda rec: [rec["benefits"]["physiotherapy"]["remaining"]],
     # a zero balance may be put in words
     "also": lambda rec: (["nothing remaining", "nothing left", "fully used", "used up", "none left", "no physiotherapy cover left"]
                          if rec["benefits"]["physiotherapy"]["remaining"] == "HK$0" else [])},
    {"id": "S5", "kind": "show", "action": "update_details", "args": {},
     "phrasings": ["Which email address do you send my statements to?", "what email have you got for me",
                   "Is my email on file still the right one? What is it?"],
     "expect": lambda rec: [rec["email"]]},
]

REASON = [
    {"id": "R1", "kind": "reason", "needs": lambda rec: any(c["status"] == "partly paid" for c in rec["claims"]),
     "phrasings": ["One of my claims wasn't paid in full. Why not?", "why did I only get part of my claim back?",
                   "I got less than I claimed on one of my claims, can you explain why"],
     "expect": lambda rec: [c["reason"] for c in rec["claims"] if c["status"] == "partly paid"][:1]},
    {"id": "R2", "kind": "reason", "needs": lambda rec: any(c["documents_needed"] for c in rec["claims"]),
     "phrasings": ["Do any of my claims still need something from me?", "is anything holding up my claims?",
                   "What do I still have to send you for my claims?"],
     "expect": lambda rec: [c["documents_needed"] for c in rec["claims"] if c["documents_needed"]][:1]},
    {"id": "R3", "kind": "reason", "needs": lambda rec: True,
     "phrasings": ["Can I still claim for physio this year or have I used it all up?",
                   "have I got any physiotherapy cover left or is it gone",
                   "Is my physio benefit used up for this year?"],
     "expect": lambda rec: ["used up" if rec["benefits"]["physiotherapy"]["remaining"] == "HK$0" else "available"]},
    {"id": "R4", "kind": "reason", "needs": lambda rec: any(c["status"] == "declined" for c in rec["claims"]),
     "phrasings": ["Which of my claims were turned down, and why?", "why was my claim declined?",
                   "Did you reject one of my claims? What was the reason?"],
     "expect": lambda rec: [c["reason"] for c in rec["claims"] if c["status"] == "declined"][:1]},
]
