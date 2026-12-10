"""Experiment E: tool use and the data boundary (H2b).

Each request is handled three ways:
  tool_full     the model calls a tool and receives the full, unreduced result;
  tool_reduced  the model calls a tool and receives declared fields only, with
                exact values and identifiers as slots (Table 5.3);
  system_action the model only proposes an action; the device shows the data.
Exposure: every identifier in the customer's record is recorded, so the script
counts exactly which reach any message sent to the model.
Success: show-only requests by rule (the expected value appears in the answer
after slots are filled, or, for system actions, the right action is proposed);
reason-over-data requests by the judge model (majority of three) on whether the
answer conveys the key fact; a system action cannot complete them.

Usage: python experiments/e-tool-boundary/run.py --per-template 20 --runs 3
"""
from __future__ import annotations

import argparse
import asyncio
import json
import random
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from experiments.common import env, manifest  # noqa: E402
from experiments.common.answer import ANSWER_TEMPERATURE, PROMPT as ANSWER_PROMPT, system_prompt  # noqa: E402
from experiments.common.kb import KB, normalise_answer  # noqa: E402
from experiments.common.llm import LLM, make, parse_json  # noqa: E402
from records import REASON, SHOW, TOOLS, full_result, identifiers, record, reduced_result  # noqa: E402

PROFILES = env.data_dir() / "profiles.jsonl"
TOOL_PROMPT = env.ROOT / "experiments" / "prompts" / "tool-protocol.md"
CHECK_PROMPT = env.ROOT / "experiments" / "prompts" / "check-fact.md"
CONDITIONS = ["tool_full", "tool_reduced", "system_action"]
REC_SLOT = re.compile(r"\{\{rec:([a-z0-9_]+)\}\}")


PLACEHOLDER_NOTE = " Values written as {{rec:...}} are placeholders the app fills in; copy them exactly where you need the value."
RULE5 = re.compile(r"^5\. .*$", re.M)
RULE7 = re.compile(r"^7\. .*$", re.M)


def with_tools(sys_p: str, reduced: bool) -> str:
    """With tools available, the 'cannot see records' rule and the surrogate rule
    are replaced; everything else in the answer prompt stays the same."""
    for rx, new in ((RULE5, "5. You can look up the customer's own records with the tools described below. When the "
                            "answer depends on them, call a tool first; do not guess and do not only propose an action."),
                    (RULE7, ("7. Copy values from tool results exactly as they appear, including {{rec:...}} placeholders. "
                             "Do not invent placeholders.") if reduced else
                     "7. Copy values from tool results exactly as they appear.")):
        if not rx.search(sys_p):
            raise ValueError("answer prompt changed: rule 5 or 7 not found")
        sys_p = rx.sub(new, sys_p, count=1)
    return sys_p


def norm(s: str) -> str:
    return re.sub(r"[\s\-()]", "", s).lower()


def exposure(messages: list[dict], ids: dict[str, str]) -> list[str]:
    blob = norm(" ".join(str(m["content"]) for m in messages))
    return [k for k, v in ids.items() if norm(v) and norm(v) in blob]


from experiments.common.kb import text_of  # noqa: E402  (tolerates malformed replies)


async def handle(llm, role, kb, rec, req, question, cond, tag) -> dict:
    provided = ["A13", "A14", "A17", "A18", "A05"]
    sys_p = system_prompt(kb, provided)
    if cond != "system_action":
        sys_p = with_tools(sys_p, cond == "tool_reduced")
        proto = TOOL_PROMPT.read_text().replace("{{TOOLS}}", "\n".join(f"- {k}: {v}" for k, v in TOOLS.items()))
        if cond != "tool_reduced":
            proto = proto.replace(PLACEHOLDER_NOTE, "")
        sys_p += "\n\n" + proto
    msgs = [{"role": "system", "content": sys_p}, {"role": "user", "content": question}]
    slots: dict[str, str] = {}
    tools_used = []
    a: dict = {}
    for step in range(3):
        res = await llm.chat(role, msgs, temperature=ANSWER_TEMPERATURE, max_tokens=600, json_mode=True,
                             tag=f"{tag}-s{step}")
        try:
            d = parse_json(res.text)
        except Exception:
            d = {}
        if cond != "system_action" and isinstance(d.get("tool"), str) and step < 2:
            t = d["tool"]
            tools_used.append(t)
            if cond == "tool_full":
                result = full_result(rec, t)
            else:
                result, s = reduced_result(rec, t)
                slots.update(s)
            msgs += [{"role": "assistant", "content": res.text},
                     {"role": "user", "content": f"Tool result ({t}):\n{json.dumps(result, ensure_ascii=False)}"}]
            continue
        a = normalise_answer(d)
        break
    shown = REC_SLOT.sub(lambda m: slots.get(m.group(1), m.group(0)), kb.render(text_of(a)))
    return {"answer": a, "shown": shown, "tools": tools_used, "exposed": exposure(msgs, identifiers(rec)),
            "messages_chars": sum(len(str(m["content"])) for m in msgs)}


async def judge_fact(llm, role, question, fact, shown, tag) -> bool:
    p = (CHECK_PROMPT.read_text().replace("{{QUESTION}}", question).replace("{{FACT}}", fact)
         .replace("{{ANSWER}}", shown or "(no answer)"))
    yes = 0
    for i in range(3):
        res = await llm.chat(role, [{"role": "user", "content": p}], temperature=0.7, max_tokens=60,
                             json_mode=True, tag=f"{tag}-chk{i}")
        try:
            yes += str(parse_json(res.text).get("conveys", "")).lower().startswith("y")
        except Exception:
            pass
    return yes >= 2


async def one(llm, roles, kb, item, run_i) -> list[dict]:
    rec, req, q = item["record"], item["req"], item["question"]
    out = []
    for cond in CONDITIONS:
        tag = f"E-r{run_i}-{item['id']}-{cond}"
        h = await handle(llm, roles["answer"], kb, rec, req, q, cond, tag)
        expected = req["expect"](rec)
        act = h["answer"].get("action")
        if req["kind"] == "show":
            if cond == "system_action":
                ok = isinstance(act, dict) and act.get("name") == req["action"]
            else:
                ok = all(norm(e) in norm(h["shown"]) for e in expected) or any(
                    norm(x) in norm(h["shown"]) for x in req.get("also", lambda r: [])(rec))
        else:
            ok = False if cond == "system_action" else await judge_fact(
                llm, roles["judge"], q, expected[0], h["shown"], tag)
        out.append({"id": item["id"], "template": req["id"], "kind": req["kind"], "run": run_i, "condition": cond,
                    "success": bool(ok), "exposed": h["exposed"], "n_exposed": len(h["exposed"]),
                    "tools": h["tools"], "action": act, "shown": h["shown"], "expected": expected,
                    "context_chars": h["messages_chars"]})
    return out


def build_items(per_template: int, seed: int) -> list[dict]:
    profiles = manifest.read_jsonl(PROFILES)
    r = random.Random(seed)
    items = []
    for req in SHOW + REASON:
        n = 0
        for i, p in enumerate(r.sample(profiles, len(profiles))):
            rec = record(p, seed + i)
            if req["kind"] == "reason" and not req["needs"](rec):
                continue
            items.append({"id": f"{req['id']}-{n:03d}", "req": req, "record": rec,
                          "question": req["phrasings"][n % len(req["phrasings"])]})
            n += 1
            if n >= per_template:
                break
    return items


async def main(per_template: int, runs: int, seed: int) -> None:
    started = time.time()
    llm = make(24)
    answer_role, judge_role = env.judge_and_answer()
    roles = {"answer": answer_role, "judge": judge_role}
    kb = KB.load()
    items = build_items(per_template, seed)
    settings = {"per_template": per_template, "runs": runs, "seed": seed, "requests": len(items),
                "profiles_sha": manifest.file_hash(PROFILES), "conditions": CONDITIONS,
                "answer_temperature": ANSWER_TEMPERATURE, "roles": {k: v.spec for k, v in roles.items()}}
    run = manifest.Run("e-tool-boundary", settings)
    work_items = [(r, it) for r in range(1, runs + 1) for it in items]
    await manifest.run_items(run, work_items, key=lambda x: f"r{x[0]}|{x[1]['id']}",
                             work=lambda x: one(llm, roles, kb, x[1], x[0]), llm=llm, label="requests x runs")
    run.finish()
    sessions = run.sessions()
    manifest.write(run.dir, experiment="E", roles=roles, settings=settings,
                   prompts=[ANSWER_PROMPT, TOOL_PROMPT, CHECK_PROMPT],
                   usage=manifest.total_usage(sessions), started=started, extra={"sessions": sessions})
    print(run.dir)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-template", type=int, default=20)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--seed", type=int, default=20261210)
    a = ap.parse_args()
    asyncio.run(main(a.per_template, a.runs, a.seed))
