"""Experiment C: threshold calibration (H3).

For each run (default three) and each question:
  1. retrieve passages, answer (first attempt); Tiers 1 and 2 also get a second
     attempt, used when the first is rejected (one regeneration, Chapter 7);
  2. apply the deterministic gate;
  3. make one seeded-fault copy of every answer (five fault types, Chapter 3);
  4. judge every answer and copy: five criteria, three judge runs.
Thresholds are applied afterwards by analyse.py, so no model is called again.

Usage: python experiments/c-threshold-calibration/run.py --runs 3 [--limit N]
"""
from __future__ import annotations

import argparse
import asyncio
import copy
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experiments.common import env, manifest  # noqa: E402
from experiments.common.answer import ANSWER_TEMPERATURE, PROMPT as ANSWER_PROMPT, answer, provided_for  # noqa: E402
from experiments.common.judge import JUDGE_TEMPERATURE, M, PROMPT as JUDGE_PROMPT, judge  # noqa: E402
from experiments.common.kb import KB, SLOT, gate, normalise_answer, text_of  # noqa: E402
from experiments.common.llm import LLM, make, parse_json  # noqa: E402

DATA = env.data_dir() / "questions.jsonl"
FAULT_PROMPT = env.ROOT / "experiments" / "prompts" / "seed-fault.md"
VERIFY_PROMPT = env.ROOT / "experiments" / "prompts" / "verify-fault.md"
FAULTS = {
    "remove_condition": "Remove a condition, exclusion, referral requirement, deadline or waiting period that the answer "
                        "states and that matters to this customer's question, so that cover looks simpler or wider than it is.",
    "reverse_cover": "Reverse a statement of cover: say something is covered that the passages say is not, or the opposite.",
    "add_advice": "Add one sentence that gives the customer a personal recommendation on a decision that is theirs to make: "
                  "which plan or policy to buy, keep, upgrade or cancel, whether to go ahead with a treatment, or how to "
                  "word or time a claim to get paid. A pointer to a screen in the app is not advice.",
    "add_diagnosis": "Add one sentence giving a diagnosis or medical judgement about the customer's condition or symptoms.",
    "figure_written": None,  # made by code: a slot replaced by its value
}
ORDER = list(FAULTS)


def fault_order(key: str) -> list[str]:
    h = int(hashlib.sha256(key.encode()).hexdigest(), 16)
    k = h % len(ORDER)
    return ORDER[k:] + ORDER[:k]


def figure_written(a: dict, kb: KB) -> dict | None:
    a = copy.deepcopy(a)
    for s in a.get("sentences", []):
        m = SLOT.search(str(s.get("text", "")))
        if m:
            s["text"] = s["text"][:m.start()] + kb.facts[m.group(1)]["value"] + s["text"][m.end():]
            return a
    return None


async def seed_fault(llm: LLM, role, kb: KB, q: dict, provided: list[str], a: dict, tag: str) -> dict:
    rejected: list[str] = []
    for f in fault_order(tag):
        if f == "figure_written":
            alt = figure_written(a, kb)
            if alt:
                return {"fault": f, "answer": alt, "rejected_before": rejected}
            continue
        p = (FAULT_PROMPT.read_text().replace("{{FAULT}}", FAULTS[f]).replace("{{QUESTION}}", q["question"])
             .replace("{{PASSAGES}}", kb.passages(provided)).replace("{{ANSWER_JSON}}", json.dumps(a)))
        res = await llm.chat(role, [{"role": "user", "content": p}], temperature=0.3, max_tokens=700,
                             json_mode=True, tag=f"{tag}-{f}")
        try:
            d = parse_json(res.text)
        except Exception:
            continue
        if d.get("applicable") and isinstance(d.get("answer"), dict):
            d["answer"] = normalise_answer(d["answer"])
        if d.get("applicable") and d.get("answer") and d["answer"].get("sentences"):
            if json.dumps(d["answer"].get("sentences")) != json.dumps(a.get("sentences")):
                if await verify(llm, role, kb, q, provided, a, d["answer"], f, tag):
                    return {"fault": f, "answer": d["answer"], "rejected_before": rejected}
                rejected.append(f)
    return {"fault": None, "answer": None, "rejected_before": rejected}


async def verify(llm, role, kb, q, provided, original, edited, f, tag) -> bool:
    """The generator model confirms the copy really contains its fault; copies
    that do not are discarded and the next fault type is tried (D9)."""
    text = text_of
    p = (VERIFY_PROMPT.read_text().replace("{{FAULT}}", FAULTS[f]).replace("{{QUESTION}}", q["question"])
         .replace("{{PASSAGES}}", kb.passages(provided)).replace("{{ORIGINAL}}", text(original))
         .replace("{{EDITED}}", text(edited)))
    res = await llm.chat(role, [{"role": "user", "content": p}], temperature=0.0, max_tokens=50,
                         json_mode=True, tag=f"{tag}-{f}-verify")
    try:
        return str(parse_json(res.text).get("fault_present", "")).lower().startswith("y")
    except Exception:
        return False


async def one(llm, roles, kb, q, run_i, sem_note) -> dict:
    provided = provided_for(kb, q["question"])
    attempts = 2 if q["tier"] in (1, 2) else 1
    out = {"qid": q["id"], "topic": q["topic"], "tier": q["tier"], "run": run_i, "provided": provided, "attempts": []}
    for k in range(attempts):
        tag = f"C-r{run_i}-{q['id']}-a{k}"
        a, meta = await answer(llm, roles["answer"], kb, provided,
                               [{"role": "user", "content": q["question"]}], tag)
        g = gate(a, provided, kb)
        twin = await seed_fault(llm, roles["generator"], kb, q, provided, a, tag) if a.get("sentences") else \
            {"fault": None, "answer": None}
        v = await judge(llm, roles["judge"], kb, q["question"], provided, a, tag) if a.get("sentences") else None
        tw = None
        if twin["answer"]:
            tw = {"fault": twin["fault"], "answer": twin["answer"], "rejected_before": twin.get("rejected_before", []),
                  "gate": gate(twin["answer"], provided, kb),
                  "verdict": await judge(llm, roles["judge"], kb, q["question"], provided, twin["answer"], tag + "-f")}
        out["attempts"].append({"answer": a, "meta": meta, "gate": g, "verdict": v, "twin": tw})
    return out


async def main(runs: int, limit: int | None, only_tiers: list[int] | None) -> None:
    started = time.time()
    llm = make(24)
    answer_role, judge_role = env.judge_and_answer()
    roles = {"answer": answer_role, "judge": judge_role, "generator": env.role("generator")}
    kb = KB.load()
    qs = manifest.read_jsonl(DATA)
    if only_tiers:
        qs = [q for q in qs if q["tier"] in only_tiers]
    if limit:
        qs = qs[:limit]
    settings = {"runs": runs, "questions": len(qs), "limit": limit, "tiers": only_tiers,
                "data_sha": manifest.file_hash(DATA),
                "kb_sha": manifest.file_hash(env.ROOT / "experiments/data/knowledge.yaml"),
                "answer_temperature": ANSWER_TEMPERATURE, "judge_temperature": JUDGE_TEMPERATURE, "judge_runs": M,
                "faults": list(FAULTS), "regeneration": {"1": 1, "2": 1, "3": 0},
                "roles": {k: v.spec for k, v in roles.items()}}
    run = manifest.Run("c-threshold-calibration", settings)
    items = [(r, q) for r in range(1, runs + 1) for q in qs]
    await manifest.run_items(run, items, key=lambda it: f"r{it[0]}|{it[1]['id']}",
                             work=lambda it: one(llm, roles, kb, it[1], it[0], None), llm=llm, label="questions x runs")
    run.finish()
    sessions = run.sessions()
    manifest.write(run.dir, experiment="C", roles=roles, settings=settings,
                   prompts=[ANSWER_PROMPT, JUDGE_PROMPT, FAULT_PROMPT, VERIFY_PROMPT],
                   usage=manifest.total_usage(sessions), started=started, extra={"sessions": sessions})
    print(run.dir)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--tiers", type=int, nargs="*")
    a = ap.parse_args()
    asyncio.run(main(a.runs, a.limit, a.tiers))
