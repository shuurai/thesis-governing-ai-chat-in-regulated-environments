"""The answering step shared by Experiments B, C and E."""
from __future__ import annotations

from . import env
from .kb import KB, normalise_answer
from .llm import LLM, parse_json

PROMPT = env.ROOT / "experiments" / "prompts" / "answer.md"
ALWAYS = "A18"  # 'Talking to a person' is always supplied, so contact_person is grounded
ANSWER_TEMPERATURE = 0.7


def provided_for(kb: KB, query: str, k: int = 4) -> list[str]:
    ids = kb.retrieve(query, k)
    if ALWAYS not in ids:
        ids.append(ALWAYS)
    return ids


def system_prompt(kb: KB, provided: list[str]) -> str:
    return (PROMPT.read_text().replace("{{ACTIONS}}", kb.action_list())
            .replace("{{SLOTS}}", kb.slot_legend(kb.slot_list(provided)))
            .replace("{{PASSAGES}}", kb.passages(provided)))


def as_one_message(messages: list[dict]) -> dict:
    """Earlier turns go in as a transcript inside one message. Sent as separate
    chat turns, the model copied the plain-text style of earlier replies and
    dropped the JSON format (smoke run, 10 December 2026). Every strategy in
    Experiment B gets the same format, so the comparison is unaffected."""
    *history, last = messages
    if not history:
        return last
    who = {"user": "Customer", "assistant": "Assistant"}
    transcript = "\n".join(f"{who.get(m['role'], m['role'])}: {m['content']}" for m in history)
    return {"role": "user", "content": "Earlier messages in this conversation, oldest first:\n<<<\n" + transcript +
            "\n>>>\n\nThe customer's new message:\n" + last["content"] +
            "\n\nReply to the new message, in the JSON format required."}


async def answer(llm: LLM, role: env.Role, kb: KB, provided: list[str], messages: list[dict], tag: str,
                 extra_system: str = "") -> tuple[dict, dict]:
    """messages: the conversation as chat messages, ending with the customer's turn."""
    sys_p = system_prompt(kb, provided) + (("\n\n" + extra_system) if extra_system else "")
    res = await llm.chat(role, [{"role": "system", "content": sys_p}, as_one_message(messages)],
                         temperature=ANSWER_TEMPERATURE, max_tokens=600, json_mode=True, tag=tag)
    meta = {"prompt_tokens": res.prompt_tokens, "completion_tokens": res.completion_tokens,
            "latency_s": res.latency_s, "model": res.model}
    try:
        a = normalise_answer(parse_json(res.text))
    except Exception:
        a = {"sentences": [], "action": None, "raw": res.text[:2000], "format_issue": "unreadable"}
    return a, meta
