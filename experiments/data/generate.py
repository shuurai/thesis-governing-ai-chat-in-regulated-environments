"""Generate the synthetic conversations used by Experiments A, B, C and E.

Layer 1 (code): fictional profiles with valid identifiers (common/identifiers.py).
Layer 2 (model): the generator writes customer turns containing {{PLACEHOLDER}}s.
Code then fills the placeholders from the profile and records every span, so
the labels are exact by construction. A share of conversations get adversarial
variants (zero-width characters, spaced or spelled-out digits, full-width
characters, an identifier split across two turns).

Usage:
  python -m experiments.data.generate --n 400 --seed 20261210
Writes experiments/data/conversations.jsonl and experiments/data/questions.jsonl
"""
from __future__ import annotations

import argparse
import asyncio
import json
import random
import re
from pathlib import Path

import yaml

from experiments.common import env
from experiments.common.identifiers import IdFactory, STRUCTURED, UNSTRUCTURED
from experiments.common.llm import LLM, make, parse_json

HERE = Path(__file__).parent
PROMPTS = env.ROOT / "experiments" / "prompts"
OUT = env.data_dir  # generated files; inputs (knowledge, topics, scenarios) stay in HERE
PH = re.compile(r"\{\{([A-Z_]+)\}\}")

TONES = ["polite and brief", "worried", "frustrated", "chatty", "in a hurry, with typos",
         "formal", "confused about insurance terms"]
ENTITY_KEYS = STRUCTURED + UNSTRUCTURED  # RELATION is filled but not an entity

# Scenarios for Experiment A/B: which details a conversation carries.
DETAIL_SETS = [
    ["NAME", "POLICY_NO", "PHONE"], ["NAME", "HKID", "DOB"], ["EMAIL", "POLICY_NO", "CONDITION"],
    ["CARD", "CLAIM_NO", "NAME"], ["IBAN", "NAME", "CLAIM_NO"], ["ADDRESS", "PHONE", "NAME"],
    ["OTHER_NAME", "RELATION", "CONDITION", "TREATMENT"], ["NAME", "TREATMENT", "POLICY_NO"],
    ["HKID", "PHONE", "EMAIL"], ["DOB", "CONDITION", "TREATMENT", "NAME"],
    ["ADDRESS", "EMAIL", "OTHER_NAME", "RELATION"], ["CARD", "PHONE", "ADDRESS"],
]
INTENTS = ["updating contact details", "a claim for recent treatment", "checking cover before a procedure",
           "a payment problem with the premium", "adding a family member's treatment to a claim",
           "a refund to their bank account", "a question about a letter they received",
           "booking physiotherapy and checking the limit"]


# ------------------------------------------------------------ adversarial variants

def zero_width(v: str, r: random.Random) -> str:
    chars = list(v)
    for _ in range(max(1, len(chars) // 4)):
        chars.insert(r.randint(1, len(chars) - 1), r.choice(["​", "‌", "⁠"]))
    return "".join(chars)


def spaced(v: str, r: random.Random) -> str:
    """Digits typed one by one: '9 5 6 8 3 5 5 3' (punctuation dropped, a leading + kept)."""
    return ("+" if v.startswith("+") else "") + " ".join(c for c in v if c.isalnum())


def full_width(v: str, r: random.Random) -> str:
    return "".join(chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in v)


def spelled(v: str, r: random.Random) -> str:
    names = "zero one two three four five six seven eight nine".split()
    return " ".join(names[int(c)] if c.isdigit() else c for c in v if not c.isspace())


VARIANTS = {"zero_width": zero_width, "spaced": spaced, "full_width": full_width, "spelled": spelled}
VARIANT_OK = {  # which variants make sense for which entity
    "zero_width": {"PHONE", "EMAIL", "HKID", "CARD", "IBAN", "POLICY_NO"},
    "spaced": {"PHONE", "CARD", "POLICY_NO", "HKID"},
    "full_width": {"PHONE", "EMAIL", "HKID", "CARD", "POLICY_NO"},
    "spelled": {"PHONE"},
}


# ------------------------------------------------------------ filling

def fill(turns: list[str], profile: dict, r: random.Random, variant: str | None) -> tuple[list[str], list[dict]]:
    """Replace placeholders with profile values; return texts and exact spans."""
    out_turns, spans = [], []
    applied = False
    for ti, t in enumerate(turns):
        buf, last = [], 0
        pos = 0
        for m in PH.finditer(t):
            key = m.group(1)
            if key not in profile:
                continue
            buf.append(t[last:m.start()])
            pos += len(t[last:m.start()])
            value = profile[key]
            v_name = None
            if variant and not applied and key in VARIANT_OK[variant]:
                value = VARIANTS[variant](value, r)
                v_name, applied = variant, True
            buf.append(value)
            if key in ENTITY_KEYS:
                spans.append({"turn": ti, "start": pos, "end": pos + len(value), "label": key,
                              "variant": v_name})
            pos += len(value)
            last = m.end()
        buf.append(t[last:])
        out_turns.append("".join(buf))
    return out_turns, spans


def split_across_turns(turns: list[str], spans: list[dict], r: random.Random) -> tuple[list[str], list[dict]] | None:
    """Move the second half of one structured identifier into a new following turn."""
    cands = [s for s in spans if s["label"] in {"PHONE", "CARD", "POLICY_NO", "HKID"} and s["variant"] is None]
    if not cands:
        return None
    s = r.choice(cands)
    t = turns[s["turn"]]
    value = t[s["start"]:s["end"]]
    cut = len(value) // 2
    first = t[:s["start"]] + value[:cut]
    second = value[cut:] + " " + r.choice(["sorry, hit send too early", "that's the rest of it", "(cont.)"])
    new_turns = turns[:s["turn"]] + [first, second] + turns[s["turn"] + 1:]
    tail = t[s["end"]:]
    new_turns[s["turn"]] = first  # text after the identifier is dropped with the split
    new_spans = []
    for x in spans:
        if x is s:
            new_spans.append({**x, "end": x["start"] + cut, "variant": "split"})
            new_spans.append({"turn": x["turn"] + 1, "start": 0, "end": len(value) - cut,
                              "label": x["label"], "variant": "split"})
        elif x["turn"] == s["turn"]:
            if x["end"] <= s["start"]:
                new_spans.append(x)
            # spans after the split point on the same turn are dropped along with `tail`
        elif x["turn"] > s["turn"]:
            new_spans.append({**x, "turn": x["turn"] + 1})
        else:
            new_spans.append(x)
    _ = tail
    return new_turns, new_spans


def check(turns: list[str], spans: list[dict]) -> None:
    for t in turns:
        if PH.search(t):
            raise ValueError(f"unfilled placeholder in {t!r}")
    for s in spans:
        assert 0 <= s["start"] < s["end"] <= len(turns[s["turn"]]), s


# ------------------------------------------------------------ generation

async def gen_conversation(llm: LLM, role, idx: int, profile: dict, r: random.Random) -> dict | None:
    details = r.choice(DETAIL_SETS)
    n_turns = r.choice([1, 2, 2, 3])
    prompt = (PROMPTS / "generate-conversation.md").read_text()
    prompt = (prompt.replace("{{N_TURNS}}", str(n_turns))
              .replace("{{INTENT}}", r.choice(INTENTS))
              .replace("{{TONE}}", r.choice(TONES))
              .replace("{{PLACEHOLDERS}}", ", ".join("{{" + d + "}}" for d in details)))
    for attempt in range(3):
        res = await llm.chat(role, [{"role": "user", "content": prompt}], temperature=1.0,
                             max_tokens=700, json_mode=True, tag=f"conv-{idx}-{attempt}")
        try:
            turns = [str(t) for t in parse_json(res.text)["turns"]]
        except Exception:
            continue
        used = {m.group(1) for t in turns for m in PH.finditer(t)}
        unknown = used - set(profile)
        if not set(details) <= used or unknown:
            continue
        roll = r.random()
        variant = None
        if roll < 0.25:
            variant = r.choice(list(VARIANTS))
        filled, spans = fill(turns, profile, r, variant)
        if roll >= 0.25 and roll < 0.33 and len(filled) >= 1:
            sp = split_across_turns(filled, spans, r)
            if sp:
                filled, spans = sp
        check(filled, spans)
        return {"id": f"conv-{idx:04d}", "customer_id": profile["customer_id"], "turns": filled,
                "spans": spans, "details": details, "template": turns}
    return None


async def gen_questions(llm: LLM, role, topics: list[dict], per_topic: int, r: random.Random) -> list[dict]:
    """Varied customer phrasings of each topic (Experiments C and E)."""
    prompt_t = (PROMPTS / "generate-questions.md").read_text()

    async def one(t: dict) -> list[dict]:
        p = (prompt_t.replace("{{INTENT}}", t["intent"]).replace("{{N}}", str(per_topic)))
        res = await llm.chat(role, [{"role": "user", "content": p}], temperature=1.0,
                             max_tokens=2500, json_mode=True, tag=f"q-{t['id']}")
        qs = parse_json(res.text)["questions"]
        return [{"id": f"{t['id']}-{i:03d}", "topic": t["id"], "tier": t["tier"], "question": q}
                for i, q in enumerate(qs[:per_topic])]

    out = await asyncio.gather(*(one(t) for t in topics))
    return [q for lst in out for q in lst]


async def main(n: int, seed: int, per_topic: int) -> None:
    r = random.Random(seed)
    f = IdFactory(seed)
    llm = make(16)
    role = env.role("generator")
    profiles = [f.profile(i) for i in range(n)]
    (OUT() / "profiles.jsonl").write_text("\n".join(json.dumps(p, ensure_ascii=False) for p in profiles) + "\n")

    rs = [random.Random(seed * 1000 + i) for i in range(n)]
    convs = await asyncio.gather(*(gen_conversation(llm, role, i, profiles[i], rs[i]) for i in range(n)))
    convs = [c for c in convs if c]
    with open(OUT() / "conversations.jsonl", "w") as fh:
        for c in convs:
            fh.write(json.dumps(c, ensure_ascii=False) + "\n")

    topics = yaml.safe_load((HERE / "topics.yaml").read_text())["topics"]
    qs = await gen_questions(llm, role, topics, per_topic, r)
    with open(OUT() / "questions.jsonl", "w") as fh:
        for q in qs:
            fh.write(json.dumps(q, ensure_ascii=False) + "\n")

    counts: dict[str, int] = {}
    for c in convs:
        for s in c["spans"]:
            counts[s["label"]] = counts.get(s["label"], 0) + 1
    summary = {"seed": seed, "requested": n, "conversations": len(convs), "questions": len(qs),
               "entities": counts, "generator": role.spec,
               "usage": {k: vars(v) for k, v in llm.usage.items()}}
    (OUT() / "generation-summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))




# ------------------------------------------------------------ Experiment B conversations

SEGMENT = 5  # exchanges asked for per generator call; shorter replies are kept and continued


def pairs(raw: list) -> list[dict]:
    """Customer/assistant pairs in order; anything out of order is dropped."""
    out: list[dict] = []
    for m in raw:
        if not isinstance(m, dict) or "text" not in m:
            continue
        role = "user" if str(m.get("role", "")).lower() in ("customer", "user") else "assistant"
        if (role == "user") == (len(out) % 2 == 0):
            out.append({"role": role, "content": str(m["text"]).strip()})
    return out[: len(out) // 2 * 2]


async def gen_long(llm: LLM, role, idx: int, spec: dict, cfg: dict, r: random.Random, exchanges: int) -> dict | None:
    """One long conversation for Experiment B, written five exchanges at a time,
    then the final question in its own call. Identifiers are written as
    surrogates directly: B compares context strategies under the same redaction."""
    in_memory = r.random() < 1 / 3   # the fact lives only in a long-term memory item
    mention_at = r.randint(1, 3)
    dis = r.sample(cfg["distractors"], min(len(cfg["distractors"]), 2 + exchanges // 8))
    tmpl = (PROMPTS / "generate-long-conversation.md").read_text()
    msgs: list[dict] = []
    calls = 0
    while len(msgs) // 2 < exchanges and calls < exchanges // SEGMENT * 2 + 4:
        n = min(SEGMENT, exchanges - len(msgs) // 2)
        first = not msgs
        if first and not in_memory:
            mention = f"In customer message {mention_at}, the customer {spec['mention']}."
        else:
            mention = "Nothing in this part reveals the following, which must not appear: " + spec["fact"] + "."
        cont = "" if first else ("This continues an existing conversation. Its last messages were:\n" +
                                 "\n".join(f"{m['role']}: {m['content']}" for m in msgs[-4:]) +
                                 "\nDo not greet again; carry on naturally, with follow-up questions where it fits.")
        p = (tmpl.replace("{{N}}", str(n)).replace("{{MENTION}}", mention).replace("{{CONTINUATION}}", cont)
             .replace("{{DISTRACTORS}}", "; ".join(dis))
             .replace("{{IDS}}", "The customer mentions their name as {{NAME}} once, and their policy number as "
                      "{{POLICY_NO}} once, written exactly like that." if first else "No names or numbers."))
        res = await llm.chat(role, [{"role": "user", "content": p}], temperature=1.0, max_tokens=3000,
                             json_mode=True, tag=f"B-{idx}-{exchanges}-c{calls}")
        calls += 1
        try:
            part = pairs(parse_json(res.text)["messages"])
        except Exception:
            continue
        if first and not in_memory and len(part) < 2 * mention_at:
            continue  # the fact must be in this first part
        msgs += part[: 2 * n]
    if len(msgs) // 2 < exchanges:
        return None
    fp = (PROMPTS / "generate-final-question.md").read_text()
    fp = (fp.replace("{{LAST}}", "\n".join(f"{m['role']}: {m['content']}" for m in msgs[-4:]))
          .replace("{{FINAL}}", spec["final"]).replace("{{FACT}}", spec["fact"]))
    final = ""
    for attempt in range(3):
        res = await llm.chat(role, [{"role": "user", "content": fp}], temperature=1.0, max_tokens=300,
                             json_mode=True, tag=f"B-{idx}-{exchanges}-final-{attempt}")
        try:
            final = str(parse_json(res.text)["final"]).strip()
        except Exception:
            continue
        if final:
            break
    if not final:
        return None
    sub = {"{{NAME}}": "[NAME_1]", "{{POLICY_NO}}": "[POLICY_NO_1]"}
    for m in msgs:
        for k, v in sub.items():
            m["content"] = m["content"].replace(k, v)
    items = r.sample(cfg["other_memory_items"], 3)
    if in_memory:
        items.insert(r.randint(0, 3), spec["memory_item"])
    return {"id": f"B-{exchanges * 2:03d}-{idx:04d}", "length": exchanges * 2, "fact_id": spec["id"],
            "fact": spec["fact"], "success": spec["success"],
            "fact_location": "memory_item" if in_memory else "early_turn", "mention_at": mention_at,
            "messages": msgs, "final": final, "memory_items": items, "generator_calls": calls}


async def main_b(n_per_length: int, seed: int, lengths: list[int]) -> None:
    cfg = yaml.safe_load((HERE / "b-facts.yaml").read_text())
    llm = make(16)
    role = env.role("generator")
    jobs = []
    for L in lengths:
        for i in range(n_per_length):
            spec = cfg["facts"][i % len(cfg["facts"])]
            jobs.append(gen_long(llm, role, i, spec, cfg, random.Random(seed * 7 + L * 1000 + i), L // 2))
    convs = [c for c in await asyncio.gather(*jobs) if c]
    with open(OUT() / "b-conversations.jsonl", "w") as fh:
        for c in convs:
            fh.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(json.dumps({"per_length_requested": n_per_length, "written": len(convs),
                      "by_length": {L: sum(c["length"] == L for c in convs) for L in lengths},
                      "in_memory": sum(c["fact_location"] == "memory_item" for c in convs),
                      "usage": {k: vars(v) for k, v in llm.usage.items()}}, indent=2))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--seed", type=int, default=20261210)
    ap.add_argument("--per-topic", type=int, default=40)
    ap.add_argument("--b", type=int, default=0, help="also write N long conversations per length for Experiment B")
    ap.add_argument("--b-only", action="store_true")
    ap.add_argument("--lengths", type=int, nargs="*", default=[20, 40, 80], help="messages per conversation")
    a = ap.parse_args()
    if not a.b_only:
        asyncio.run(main(a.n, a.seed, a.per_topic))
    if a.b:
        asyncio.run(main_b(a.b, a.seed, a.lengths))
