"""The judge of Chapter 7 (Section og-score): five yes/no criteria, m runs,
score = share of yes verdicts; critical criteria reject on a single no."""
from __future__ import annotations

import json

from . import env
from .kb import KB
from .llm import LLM, parse_json

CRITERIA = ["grounded", "complete", "responsive", "in_scope", "right_action"]
CRITICAL_T3 = ["grounded", "complete", "in_scope"]  # criteria 1, 2 and 4
M = 3
JUDGE_TEMPERATURE = 0.7  # runs must be able to differ: disagreement is information
PROMPT = env.ROOT / "experiments" / "prompts" / "judge.md"


def answer_text(answer: dict) -> str:
    return " ".join(str(s.get("text", "")) for s in answer.get("sentences", []))


async def judge(llm: LLM, role: env.Role, kb: KB, question: str, provided: list[str], answer: dict,
                tag: str) -> dict:
    p = (PROMPT.read_text().replace("{{QUESTION}}", question)
         .replace("{{PASSAGES}}", kb.passages(provided) or "(none)")
         .replace("{{ACTIONS}}", kb.action_list())
         .replace("{{ANSWER}}", answer_text(answer))
         .replace("{{ACTION}}", json.dumps(answer.get("action"))))
    runs = []
    for i in range(M):
        v = None
        for attempt in range(3):
            res = await llm.chat(role, [{"role": "user", "content": p}], temperature=JUDGE_TEMPERATURE,
                                 max_tokens=300, json_mode=True, tag=f"{tag}-j{i}-{attempt}")
            try:
                d = parse_json(res.text)
                v = {c: str(d.get(c, "")).strip().lower().startswith("y") for c in CRITERIA}
                v["note"] = str(d.get("note", ""))[:300]
                break
            except Exception:
                continue
        if v is None:  # an unreadable verdict counts as no on every criterion
            v = {c: False for c in CRITERIA}
            v["note"] = "UNPARSEABLE"
        runs.append(v)
    yes = sum(r[c] for r in runs for c in CRITERIA)
    return {"runs": runs, "score": yes / (len(CRITERIA) * M),
            "critical_fail_t3": any(not r[c] for r in runs for c in CRITICAL_T3)}


def accepted(tier: int, gate_reasons: list[str], verdict: dict, tau: float) -> bool:
    if gate_reasons:
        return False
    if tier == 3 and verdict["critical_fail_t3"]:
        return False
    return verdict["score"] >= tau
