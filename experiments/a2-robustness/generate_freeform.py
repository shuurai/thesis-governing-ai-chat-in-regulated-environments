"""Free-form identifiers for check A2: the generator writes customer messages
containing given identifier values, formatted however it likes. Code checks
that each value's letters and digits are all there, in order, in the text the
model says it used; items that fail are discarded and counted, so every kept
label is exact.

Usage: python experiments/a2-robustness/generate_freeform.py --n 240
Writes experiments/data/a2-freeform.jsonl and a2-freeform-summary.json
"""
from __future__ import annotations

import argparse
import asyncio
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experiments.common import env  # noqa: E402
from experiments.common.identifiers import IdFactory  # noqa: E402
from experiments.common.llm import make, parse_json  # noqa: E402

PROMPT = env.ROOT / "experiments" / "prompts" / "generate-freeform.md"
TYPES = ["PHONE", "HKID", "CARD", "IBAN", "POLICY_NO", "EMAIL"]
LABEL = {"PHONE": "phone number", "HKID": "HKID", "CARD": "card number", "IBAN": "bank account (IBAN)",
         "POLICY_NO": "policy number", "EMAIL": "email address"}
INTENTS = ["a refund to their bank account", "updating contact details", "a payment problem",
           "checking a claim", "a question about their policy", "a premium charged twice"]
TONES = ["casual, with typos", "polite", "in a hurry", "frustrated", "formal"]
WORDS = {"zero": "0", "oh": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
         "six": "6", "seven": "7", "eight": "8", "nine": "9"}


def canon(text: str, kind: str) -> str:
    """Letters and digits only, digit words turned into digits; for emails 'at'/'dot' become @ and ."""
    from experiments.common.rules import normalise
    t = normalise(text)[0].lower()
    if kind == "EMAIL":
        t = re.sub(r"\s*\(?\[?\bat\b\]?\)?\s*", "@", t)
        t = re.sub(r"\s*\(?\[?\bdot\b\]?\)?\s*", ".", t)
        return re.sub(r"[^a-z0-9@._%+-]", "", t)
    t = re.sub(r"\b(" + "|".join(WORDS) + r")\b", lambda m: WORDS[m.group(1)], t)
    return re.sub(r"[^a-z0-9]", "", t)


def faithful(kind: str, value: str, written: str) -> bool:
    a, b = canon(value, kind), canon(written, kind)
    if kind == "PHONE":
        return re.sub(r"\D", "", a)[-8:] == re.sub(r"\D", "", b)[-8:] and len(re.sub(r"\D", "", b)) in (8, 11)
    return a == b


async def one(llm, role, i: int, f: IdFactory, r: random.Random) -> tuple[dict | None, str]:
    kinds = [TYPES[i % len(TYPES)], TYPES[(i * 5 + 1) % len(TYPES)]]
    if kinds[0] == kinds[1]:
        kinds[1] = TYPES[(i + 3) % len(TYPES)]
    p = f.profile(i)
    values = {k: p[k] for k in kinds}
    prompt = (PROMPT.read_text().replace("{{INTENT}}", r.choice(INTENTS)).replace("{{TONE}}", r.choice(TONES))
              .replace("{{VALUES}}", "\n".join(f"- {k} ({LABEL[k]}): {v}" for k, v in values.items())))
    res = await llm.chat(role, [{"role": "user", "content": prompt}], temperature=1.0, max_tokens=500,
                         json_mode=True, tag=f"A2-ff-{i}")
    try:
        d = parse_json(res.text)
        msg, written = str(d["message"]), d["written_as"]
    except Exception:
        return None, "unreadable"
    spans = []
    for k, v in values.items():
        w = str(written.get(k, ""))
        pos = msg.find(w) if w else -1
        if pos < 0:
            return None, f"{k}: written_as not found in message"
        if not faithful(k, v, w):
            return None, f"{k}: letters or digits changed"
        spans.append({"label": k, "start": pos, "end": pos + len(w), "value": v, "written": w})
    return {"id": f"ff-{i:04d}", "message": msg, "spans": spans}, "ok"


async def main(n: int, seed: int) -> None:
    llm = make(8)
    role = env.role("generator")
    f = IdFactory(seed)
    results = await asyncio.gather(*(one(llm, role, i, f, random.Random(seed + i)) for i in range(n)))
    kept = [x for x, why in results if x]
    reasons: dict[str, int] = {}
    for x, why in results:
        if not x:
            key = why.split(":")[-1].strip()
            reasons[key] = reasons.get(key, 0) + 1
    out = env.data_dir()
    with open(out / "a2-freeform.jsonl", "w") as fh:
        for x in kept:
            fh.write(json.dumps(x, ensure_ascii=False) + "\n")
    by_type: dict[str, int] = {}
    for x in kept:
        for s in x["spans"]:
            by_type[s["label"]] = by_type.get(s["label"], 0) + 1
    summary = {"seed": seed, "requested": n, "kept": len(kept), "discarded": reasons, "by_type": by_type,
               "generator": role.spec, "usage": {k: vars(v) for k, v in llm.usage.items()}}
    (out / "a2-freeform-summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=240)
    ap.add_argument("--seed", type=int, default=20261211)
    a = ap.parse_args()
    asyncio.run(main(a.n, a.seed))
