"""Follow-up check A2: how the redaction layers cope with identifiers that do
not follow the expected format. Added after Experiment A's main run; reported
beside H2, not as part of its pre-registered verdict.

Two parts, scored as in Experiment A (an identifier is found only if every
letter and digit is covered):
  typos      each plain structured identifier in Experiment A's conversations
             gets each of five typing errors (variants.py): wrong digit,
             transposed digits, extra character, dropped character, loose
             separators. Made by code, so positions are exact; whether the
             mistyped value still passes its check digit is recorded.
  free-form  messages in which the generator wrote given values in its own
             formatting (generate_freeform.py).
Detectors as in A: rules alone, each NER model alone, rules + each model.

Usage: python experiments/a2-robustness/run.py --models models/newmean-pii-small models/rampart
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from experiments.common import env, manifest, stats  # noqa: E402
from experiments.common.identifiers import hkid_ok, iban_ok, luhn_ok, policy_ok  # noqa: E402
from experiments.common.rules import detect, merge  # noqa: E402
from variants import KINDS, TARGETS, mutate  # noqa: E402

SEED = 20261211
def _safe(f):
    def g(v: str) -> bool:
        try:
            return bool(f(v))
        except (ValueError, IndexError):
            return False  # characters the validator cannot read: not a valid identifier
    return g


CHECK = {k: _safe(f) for k, f in {"HKID": hkid_ok, "CARD": luhn_ok, "IBAN": iban_ok, "POLICY_NO": policy_ok}.items()}


def covered(start: int, end: int, text: str, det) -> bool:
    need = {i for i in range(start, end) if text[i].isalnum()}
    have = set()
    for d in det:
        have.update(range(d.start, d.end))
    return need <= have


def typo_units(convs: list[dict]):
    for c in convs:
        for si, s in enumerate(c["spans"]):
            if s["label"] not in TARGETS or s["variant"]:
                continue
            turn = c["turns"][s["turn"]]
            value = turn[s["start"]:s["end"]]
            for kind in ["none"] + KINDS:
                if kind == "none":
                    new = value
                else:
                    r = random.Random(f"{SEED}|{c['id']}|{si}|{kind}")
                    new = mutate(value, kind, r)
                    if new is None or new == value:
                        continue
                text = turn[:s["start"]] + new + turn[s["end"]:]
                valid = CHECK[s["label"]](new) if s["label"] in CHECK else None
                yield {"part": "typos", "unit": f"{c['id']}|{si}", "label": s["label"], "kind": kind,
                       "text": text, "start": s["start"], "end": s["start"] + len(new), "still_valid": valid}


def freeform_units(rows: list[dict]):
    for x in rows:
        for s in x["spans"]:
            yield {"part": "free-form", "unit": x["id"], "label": s["label"], "kind": "free-form",
                   "text": x["message"], "start": s["start"], "end": s["end"], "still_valid": None,
                   "written": s["written"]}


def main(models: list[Path]) -> None:
    started = time.time()
    data = env.data_dir()
    convs = manifest.read_jsonl(data / "conversations.jsonl")
    ff_path = data / "a2-freeform.jsonl"
    ff = manifest.read_jsonl(ff_path) if ff_path.exists() else []
    from experiments.common.ner import OnnxNer
    ners = [OnnxNer(m, m.name) for m in models]
    units = list(typo_units(convs)) + list(freeform_units(ff))
    rows, cache = [], {}
    for u in units:
        if u["text"] not in cache:
            rs = detect(u["text"])
            cache.clear()
            cache[u["text"]] = {"rules": rs, **{n.name: n.detect(u["text"]) for n in ners}}
        det = cache[u["text"]]
        hits = {"rules": covered(u["start"], u["end"], u["text"], det["rules"])}
        for n in ners:
            hits[f"model-only:{n.name}"] = covered(u["start"], u["end"], u["text"], det[n.name])
            hits[f"hybrid:{n.name}"] = covered(u["start"], u["end"], u["text"], merge(det["rules"], det[n.name]))
        rows.append({k: u[k] for k in ("part", "unit", "label", "kind", "still_valid")} |
                    {"value_as_typed": u["text"][u["start"]:u["end"]], "hits": hits})

    out = manifest.results_dir("a2-robustness")
    manifest.write_jsonl_gz(out / "outputs.jsonl.gz", rows)

    detectors = list(rows[0]["hits"]) if rows else []
    groups = defaultdict(list)
    for r in rows:
        for d in detectors:
            groups[(r["part"], r["kind"], "all", d)].append(int(r["hits"][d]))
            groups[(r["part"], r["kind"], r["label"], d)].append(int(r["hits"][d]))
    table = []
    for (part, kind, label, d), v in sorted(groups.items()):
        m, lo, hi = stats.prop_ci(v)
        table.append({"part": part, "kind": kind, "label": label, "detector": d, "n": len(v),
                      "recall": m, "lo": lo, "hi": hi})
    with open(out / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)
    still_valid = defaultdict(lambda: [0, 0])
    for r in rows:
        if r["part"] == "typos" and r["still_valid"] is not None and r["kind"] != "none":
            still_valid[r["kind"]][0] += int(r["still_valid"])
            still_valid[r["kind"]][1] += 1
    headline = {f"{x['part']}/{x['kind']}/{x['detector']}": round(x["recall"], 3)
                for x in table if x["label"] == "all"}
    report = {"units": len(rows), "freeform_messages": len(ff),
              "still_valid_after_typo": {k: {"valid": a, "n": b} for k, a, b in
                                         ((k, *v) for k, v in still_valid.items())},
              "recall_all_labels": headline}
    (out / "analysis.json").write_text(json.dumps(report, indent=2))
    manifest.write(out, experiment="A2", roles={}, settings={
        "seed": SEED, "kinds": KINDS, "targets": sorted(TARGETS),
        "data_sha": manifest.file_hash(data / "conversations.jsonl"),
        "freeform_sha": manifest.file_hash(ff_path) if ff_path.exists() else None,
        "models": {n.name: {"onnx": n.onnx_path.name, "size_mb": round(n.size_mb, 2)} for n in ners},
        "status": "follow-up check added after Experiment A's main run; not part of the H2 verdict"},
        prompts=[env.ROOT / "experiments/prompts/generate-freeform.md"], usage={}, started=started)
    for k, v in headline.items():
        print(f"{k:60s} {v}")
    print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", type=Path, default=[])
    main(ap.parse_args().models)
