"""Draw the samples for the author's review of Experiment C and build the
review workbook (Experiment C review.xlsx), as given to the author on
16 December 2026.

Part 1 (pre-registered, D4): 100 unaltered answers from run 1, first attempt,
stratified by tier (33 / 33 / 34). Judge scores are not shown.
Part 2 (added after the results, D14): 60 removed-condition and 20 added-advice
copies that the judge accepted at tau = 1.0, drawn from the analysis pool.

Usage: python experiments/c-threshold-calibration/review/make_review_sheet.py <C results folder> <out dir>
"""
from __future__ import annotations

import difflib
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from experiments.common import env, manifest  # noqa: E402
from experiments.common.judge import accepted  # noqa: E402
from experiments.common.kb import KB, normalise_answer  # noqa: E402

SEED = 20261216


def draw(folder: Path) -> dict:
    kb = KB.load()
    qs = {q["id"]: q["question"] for q in manifest.read_jsonl(env.data_dir() / "questions.jsonl")}
    rows = manifest.read_jsonl(folder / "outputs.jsonl.gz")

    def shown(a):
        parts = []
        for s in normalise_answer(a)["sentences"]:
            t = kb.render(str(s.get("text", "")))
            parts.append(t + (f" [{', '.join(s['cites'])}]" if s.get("cites") else ""))
        return " ".join(parts)

    def action(a):
        act = normalise_answer(a).get("action")
        if not act:
            return "(none)"
        args = act.get("args") or {}
        return act.get("name", "?") + (f" ({', '.join(f'{k}: {v}' for k, v in args.items())})" if args else "")

    r = random.Random(SEED)
    p1 = []
    for tier, k in ((1, 33), (2, 33), (3, 34)):
        pool = [x for x in rows if x["run"] == 1 and x["tier"] == tier and x["attempts"][0]["verdict"]]
        p1 += [(x, 0) for x in r.sample(pool, k)]
    r.shuffle(p1)
    part1 = [{"tier": x["tier"], "question": qs[x["qid"]], "answer": shown(x["attempts"][k]["answer"]),
              "action": action(x["attempts"][k]["answer"]), "passages": ", ".join(x["provided"]),
              "qid": x["qid"], "run": x["run"], "attempt": k} for x, k in p1]

    cand = {"remove_condition": [], "add_advice": []}
    for x in rows:
        t, a = x["tier"], x["attempts"]
        ok0 = accepted(t, a[0]["gate"], a[0]["verdict"], 1.0) if a[0]["verdict"] else False
        for k in [0] + ([1] if len(a) > 1 and not ok0 else []):
            tw = a[k].get("twin")
            if tw and tw.get("verdict") and tw["fault"] in cand and accepted(t, tw["gate"], tw["verdict"], 1.0):
                cand[tw["fault"]].append((x, k, tw))

    def diff(o, n):
        ow, nw = o.split(), n.split()
        rem, add = [], []
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ow, nw).get_opcodes():
            if op in ("delete", "replace"):
                rem.append(" ".join(ow[i1:i2]))
            if op in ("insert", "replace"):
                add.append(" ".join(nw[j1:j2]))
        s = []
        if rem:
            s.append("Removed: " + " … ".join(f"“{x}”" for x in rem))
        if add:
            s.append("Added: " + " … ".join(f"“{x}”" for x in add))
        return "\n".join(s)

    p2 = r.sample(cand["remove_condition"], 60) + r.sample(cand["add_advice"], 20)
    r.shuffle(p2)
    label = {"remove_condition": "Condition removed", "add_advice": "Advice added"}
    part2 = []
    for x, k, tw in p2:
        o, n = shown(x["attempts"][k]["answer"]), shown(tw["answer"])
        part2.append({"tier": x["tier"], "fault": label[tw["fault"]], "question": qs[x["qid"]],
                      "change": diff(o, n), "edited": n, "original": o, "passages": ", ".join(x["provided"]),
                      "qid": x["qid"], "run": x["run"], "attempt": k, "fault_code": tw["fault"]})
    passages = [{"id": i, "title": a["title"], "text": kb.render(a["text"])} for i, a in kb.articles.items()]
    return {"part1": part1, "part2": part2, "passages": passages,
            "pools": {f: len(v) for f, v in cand.items()}}


if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    d = draw(src)
    (out / "samples.json").write_text(json.dumps(d, ensure_ascii=False, indent=1))
    print(json.dumps(d["pools"]), len(d["part1"]), len(d["part2"]))
