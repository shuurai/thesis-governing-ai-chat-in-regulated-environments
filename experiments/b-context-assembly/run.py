"""Experiment B: context assembly (H1, usefulness and cost).

Settings fixed before the run (WRITING-LOG 2026-12-10):
- recent window W = 10 messages (one message = one turn), summary <= 1,000 characters;
- the running summary is written by the same model call as the answer
  (Chapter 6): the conversation is replayed and, from message W-2 on, each
  customer message is sent with the current summary and the recent window,
  and the model returns its answer and the updated summary. The scripted
  assistant replies are kept in the history so that every strategy sees the
  same conversation;
- the final question is answered under five contexts: full, recent, facts
  (recent + summary + all memory items), facts_matched (recent + summary +
  memory items sharing a content word with the final question), none;
- passages are retrieved once per conversation and are the same for every
  strategy;
- success: the judge model, majority of three, on whether the answer uses the
  earlier fact; consistency errors: majority says the answer contradicts it;
- token cost: prompt tokens of the final call, from the provider's usage;
  summary-update tokens are reported separately.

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

DATA = env.ROOT / "experiments" / "data" / "b-conversations.jsonl"
MEM_PROMPT = env.ROOT / "experiments" / "prompts" / "memory-update.md"
CHECK_PROMPT = env.ROOT / "experiments" / "prompts" / "check-context.md"
W = 10
SUMMARY_CHARS = 1000
STRATEGIES = ["full", "recent", "facts", "facts_matched", "none"]


def text_of(a: dict) -> str:
    return " ".join(str(s.get("text", "")) for s in a.get("sentences", []))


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
        if m["role"] != "user" or j < W - 2:
            continue
        recent = msgs[max(0, j - W):j]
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
    query = " ".join(m["content"] for m in conv["messages"] if m["role"] == "user") + " " + conv["final"] + \
        " " + " ".join(conv["memory_items"])
    provided = provided_for(kb, query, k=6)
    summary, upd = await replay_summary(llm, roles["answer"], kb, provided, conv, tag)
    final = {"role": "user", "content": conv["final"]}
    msgs = conv["messages"]
    ctx = {
        "full": (msgs, ""),
        "recent": (msgs[-W:], ""),
        "facts": (msgs[-W:], context_block(summary, conv["memory_items"])),
        "facts_matched": (msgs[-W:], context_block(summary, matched(conv["memory_items"], conv["final"]))),
        "none": ([], ""),
    }
    out = []
    for s in STRATEGIES:
        history, extra = ctx[s]
        a, meta = await answer(llm, roles["answer"], kb, provided, history + [final], f"{tag}-{s}", extra_system=extra)
        c = await check(llm, roles["judge"], conv, text_of(a), f"{tag}-{s}")
        out.append({"id": conv["id"], "fact_id": conv["fact_id"], "fact_location": conv["fact_location"],
                    "run": run_i, "strategy": s, **c, "prompt_tokens": meta["prompt_tokens"],
                    "completion_tokens": meta["completion_tokens"], "latency_s": meta["latency_s"],
                    "answer": text_of(a), "summary_chars": len(summary) if s.startswith("facts") else 0,
                    "summary": summary if s == "facts" else None,
                    "items_sent": len(conv["memory_items"]) if s == "facts" else
                    (len(matched(conv["memory_items"], conv["final"])) if s == "facts_matched" else 0),
                    "update_usage": upd if s == "facts" else None})
    return out


async def main(runs: int, limit: int | None) -> None:
    started = time.time()
    llm = make(24)
    answer_role, judge_role = env.judge_and_answer()
    roles = {"answer": answer_role, "judge": judge_role}
    kb = KB.load()
    convs = manifest.read_jsonl(DATA)[:limit] if limit else manifest.read_jsonl(DATA)
    rows = []
    for r in range(1, runs + 1):
        batch = await asyncio.gather(*(one(llm, roles, kb, c, r) for c in convs))
        rows.extend(x for b in batch for x in b)
        print(f"run {r}: {len(convs)} conversations, cost so far ${llm.total_cost():.2f}", flush=True)
    out = manifest.results_dir("b-context-assembly")
    manifest.write_jsonl_gz(out / "outputs.jsonl.gz", rows)
    manifest.write(out, experiment="B", roles=roles, settings={
        "runs": runs, "conversations": len(convs), "data_sha": manifest.file_hash(DATA), "window_messages": W,
        "summary_chars": SUMMARY_CHARS, "strategies": STRATEGIES, "answer_temperature": ANSWER_TEMPERATURE},
        prompts=[ANSWER_PROMPT, MEM_PROMPT, CHECK_PROMPT], usage=llm.usage, started=started)
    print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    asyncio.run(main(a.runs, a.limit))
