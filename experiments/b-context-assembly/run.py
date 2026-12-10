"""Experiment B: context assembly (H1, usefulness and cost).

Settings fixed before the run (D8, revised 2026-12-10; H1 in Chapter 3):
- conversations of 20, 40 and 80 messages; a budget of 1,500 tokens for the
  conversational part of the context (estimated as characters / 4 when
  assembling; measured afterwards from the provider's usage);
- strategies for the final question:
    full           every message (uncapped; the reference for quality)
    recent         the newest messages that fit the budget
    facts          the design: last W messages + running summary + all memory
                   items, trimmed to the budget (oldest recent messages dropped first)
    facts_matched  the same with only the memory items that share a content
                   word with the final question
    none           no conversational context (also the zero point for tokens)
- the running summary is written by the same model call as the answer
  (Chapter 6): the conversation is replayed, and from the point where the
  history approaches the budget each customer message is sent with the current
  summary and the recent window; the scripted assistant replies stay in the
  history so every strategy sees the same conversation;
- passages are retrieved once per conversation from the final question (six
  best matches plus 'Talking to a person'), the same for every strategy;
- success and contradiction: the judge model, majority of three;
- conversational tokens = prompt tokens of a call minus prompt tokens of the
  "none" call for the same conversation and run.

Usage: python experiments/b-context-assembly/run.py --runs 3
"""
from __future__ import annotations

import argparse
import asyncio
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experiments.common import env, manifest  # noqa: E402
from experiments.common.answer import ANSWER_TEMPERATURE, PROMPT as ANSWER_PROMPT, answer, provided_for  # noqa: E402
from experiments.common.kb import KB, _terms  # noqa: E402
from experiments.common.llm import make, parse_json  # noqa: E402

DATA = env.data_dir() / "b-conversations.jsonl"
MEM_PROMPT = env.ROOT / "experiments" / "prompts" / "memory-update.md"
CHECK_PROMPT = env.ROOT / "experiments" / "prompts" / "check-context.md"
W = 10
SUMMARY_CHARS = 1000
BUDGET = 1500  # tokens for the conversational part


def est(msgs: list[dict], extra: str = "") -> int:
    return (sum(len(m["content"]) + 12 for m in msgs) + len(extra)) // 4


def fit_recent(msgs: list[dict], budget: int, extra: str = "") -> list[dict]:
    """The newest messages that fit the budget alongside `extra`."""
    out: list[dict] = []
    for m in reversed(msgs):
        if est(out + [m], extra) > budget:
            break
        out.insert(0, m)
    while out and out[0]["role"] == "assistant":  # start on a customer message
        out.pop(0)
    return out
STRATEGIES = ["full", "recent", "facts", "facts_matched", "none"]


from experiments.common.kb import text_of  # noqa: E402  (tolerates malformed replies)


def context_block(summary: str, items: list[str]) -> str:
    parts = []
    if summary:
        parts.append("Summary of the conversation before the recent messages:\n" + summary)
    if items:
        parts.append("Things the customer has asked the app to remember:\n" + "\n".join(f"- {i}" for i in items))
    return ("Context supplied by the app:\n" + "\n\n".join(parts)) if parts else ""


def matched(items: list[str], question: str) -> list[str]:
    q = set(_terms(question))
    return [i for i in items if set(_terms(i)) & q]


async def replay_summary(llm, role, kb, provided, conv, tag) -> tuple[str, dict]:
    msgs = conv["messages"]
    summary, usage = "", {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0}
    for j, m in enumerate(msgs):
        # start summarising before anything falls out of the window or the budget
        if m["role"] != "user" or (j < W - 2 and est(msgs[:j + 1]) < 0.6 * BUDGET):
            continue
        recent = fit_recent(msgs[max(0, j - W):j], BUDGET - SUMMARY_CHARS // 4)
        extra = MEM_PROMPT.read_text().replace("{{SUMMARY}}", summary).replace("{{SUMMARY_CHARS}}", str(SUMMARY_CHARS))
        a, meta = await answer(llm, role, kb, provided, recent + [m], f"{tag}-upd{j}", extra_system=extra)
        usage["calls"] += 1
        usage["prompt_tokens"] += meta["prompt_tokens"]
        usage["completion_tokens"] += meta["completion_tokens"]
        s = a.get("summary")
        if isinstance(s, str) and s.strip():
            summary = s.strip()[:SUMMARY_CHARS]
    return summary, usage


async def check(llm, role, conv, answer_text, tag) -> dict:
    p = (CHECK_PROMPT.read_text().replace("{{FACT}}", conv["fact"]).replace("{{SUCCESS}}", conv["success"])
         .replace("{{QUESTION}}", conv["final"]).replace("{{ANSWER}}", answer_text or "(no answer)"))
    uses = contra = 0
    for i in range(3):
        res = await llm.chat(role, [{"role": "user", "content": p}], temperature=0.7, max_tokens=80,
                             json_mode=True, tag=f"{tag}-chk{i}")
        try:
            d = parse_json(res.text)
            uses += str(d.get("uses_fact", "")).lower().startswith("y")
            contra += str(d.get("contradicts", "")).lower().startswith("y")
        except Exception:
            pass
    return {"success": uses >= 2, "contradicts": contra >= 2}


async def one(llm, roles, kb, conv, run_i) -> list[dict]:
    tag = f"B-r{run_i}-{conv['id']}"
    provided = provided_for(kb, conv["final"], k=6)  # the same passages for every strategy
    summary, upd = await replay_summary(llm, roles["answer"], kb, provided, conv, tag)
    final = {"role": "user", "content": conv["final"]}
    msgs = conv["messages"]
    fin_est = est([final])
    blk_all = context_block(summary, conv["memory_items"])
    blk_m = context_block(summary, matched(conv["memory_items"], conv["final"]))
    ctx = {
        "full": (msgs, ""),
        "recent": (fit_recent(msgs, BUDGET - fin_est), ""),
        "facts": (fit_recent(msgs[-W:], BUDGET - fin_est, blk_all), blk_all),
        "facts_matched": (fit_recent(msgs[-W:], BUDGET - fin_est, blk_m), blk_m),
        "none": ([], ""),
    }
    out = []
    for s in STRATEGIES:
        history, extra = ctx[s]
        a, meta = await answer(llm, roles["answer"], kb, provided, history + [final], f"{tag}-{s}", extra_system=extra)
        c = await check(llm, roles["judge"], conv, text_of(a), f"{tag}-{s}")
        out.append({"id": conv["id"], "length": conv["length"], "fact_id": conv["fact_id"],
                    "fact_location": conv["fact_location"], "messages_sent": len(history),
                    # was the message stating the fact among those sent word for word?
                    "fact_message_sent": conv["fact_location"] == "early_turn" and
                    len(history) >= len(msgs) - 2 * (conv["mention_at"] - 1),
                    "est_conv_tokens": est(history, extra),
                    "run": run_i, "strategy": s, **c, "prompt_tokens": meta["prompt_tokens"],
                    "completion_tokens": meta["completion_tokens"], "latency_s": meta["latency_s"],
                    "answer": text_of(a), "summary_chars": len(summary) if s.startswith("facts") else 0,
                    "summary": summary if s == "facts" else None,
                    "items_sent": len(conv["memory_items"]) if s == "facts" else
                    (len(matched(conv["memory_items"], conv["final"])) if s == "facts_matched" else 0),
                    "update_usage": upd if s == "facts" else None})
    none_pt = next(o["prompt_tokens"] for o in out if o["strategy"] == "none")
    for o in out:
        o["conv_tokens"] = o["prompt_tokens"] - none_pt
    return out


async def main(runs: int, limit: int | None) -> None:
    started = time.time()
    llm = make(24)
    answer_role, judge_role = env.judge_and_answer()
    roles = {"answer": answer_role, "judge": judge_role}
    kb = KB.load()
    convs = manifest.read_jsonl(DATA)[:limit] if limit else manifest.read_jsonl(DATA)
    settings = {"runs": runs, "conversations": len(convs), "limit": limit, "data_sha": manifest.file_hash(DATA),
                "window_messages": W, "budget_tokens": BUDGET, "summary_chars": SUMMARY_CHARS,
                "strategies": STRATEGIES, "answer_temperature": ANSWER_TEMPERATURE,
                "roles": {k: v.spec for k, v in roles.items()}}
    run = manifest.Run("b-context-assembly", settings)
    items = [(r, c) for r in range(1, runs + 1) for c in convs]
    await manifest.run_items(run, items, key=lambda it: f"r{it[0]}|{it[1]['id']}",
                             work=lambda it: one(llm, roles, kb, it[1], it[0]), llm=llm, label="conversations x runs")
    run.finish()
    sessions = run.sessions()
    manifest.write(run.dir, experiment="B", roles=roles, settings=settings,
                   prompts=[ANSWER_PROMPT, MEM_PROMPT, CHECK_PROMPT],
                   usage=manifest.total_usage(sessions), started=started, extra={"sessions": sessions})
    print(run.dir)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    asyncio.run(main(a.runs, a.limit))
