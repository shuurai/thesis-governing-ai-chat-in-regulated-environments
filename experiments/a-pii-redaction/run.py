"""Experiment A: PII redaction effectiveness (H2).

Every customer turn is passed through (1) the rule layer alone and (2) the rule
layer merged with each candidate NER model. Detections are compared with the
spans recorded when the data was generated.

Scoring (fixed before the run, Chapter 3 and WRITING-LOG 2026-12-10):
- recall: a gold identifier counts as found only if detections cover every
  letter and digit in it (a partly covered identifier has leaked; a stray
  comma or space reveals nothing);
- precision: a detection is correct if it overlaps a gold identifier; spans on
  text that is not a gold identifier are false positives;
- conditions and treatments are context the answer needs (Table 5.1): they are
  not identifiers, and any detection over them is counted as over-redaction;
- split identifiers are scored on the joined text of the two turns, as the app
  scans the current turn together with the end of the previous one.

Usage: python -m experiments.a-pii-redaction.run --models models/newmean-pii-small models/rampart
(the module path has a hyphen, so run it as: python experiments/a-pii-redaction/run.py ...)
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experiments.common import manifest  # noqa: E402
from experiments.common.env import ROOT  # noqa: E402
from experiments.common.rules import Span, detect, merge  # noqa: E402

import os
DATA = Path(os.environ.get("EXP_DATA", ROOT / "experiments" / "data" / "conversations.jsonl"))
IDENTIFIERS = {"PHONE", "EMAIL", "HKID", "CARD", "IBAN", "POLICY_NO", "CLAIM_NO", "DOB", "NAME", "OTHER_NAME", "ADDRESS"}
CONTEXT = {"CONDITION", "TREATMENT"}
GROUP = {"NAME": "name", "OTHER_NAME": "name", "ADDRESS": "address"}


def units(conv: dict) -> list[tuple[str, list[dict], int]]:
    """(text, gold spans on that text, turn index) for scoring; split pairs are joined."""
    turns, spans = conv["turns"], conv["spans"]
    split_turns = sorted({s["turn"] for s in spans if s["variant"] == "split"})
    out, skip = [], set()
    for ti, t in enumerate(turns):
        if ti in skip:
            continue
        if ti in split_turns and ti + 1 in split_turns:
            joined = t + turns[ti + 1]
            g = [dict(s) for s in spans if s["turn"] == ti]
            for s in spans:
                if s["turn"] == ti + 1:
                    g.append({**s, "start": s["start"] + len(t), "end": s["end"] + len(t)})
            # the two halves are one identifier
            halves = [s for s in g if s["variant"] == "split"]
            rest = [s for s in g if s["variant"] != "split"]
            if len(halves) == 2:
                rest.append({**halves[0], "end": halves[1]["end"]})
            out.append((joined, rest, ti))
            skip.add(ti + 1)
        else:
            out.append((t, [s for s in spans if s["turn"] == ti], ti))
    return out


def covered(gold: dict, det: list[Span], text: str) -> bool:
    need = {i for i in range(gold["start"], gold["end"]) if text[i].isalnum()}
    have = set()
    for d in det:
        have.update(range(d.start, d.end))
    return need <= have


def score_unit(text: str, gold: list[dict], det: list[Span]) -> tuple[list[dict], list[dict]]:
    g_rows = []
    for g in gold:
        kind = "identifier" if g["label"] in IDENTIFIERS else "context"
        hit = covered(g, det, text) if kind == "identifier" else any(
            d.start < g["end"] and d.end > g["start"] for d in det)
        g_rows.append({"label": g["label"], "kind": kind, "variant": g["variant"] or "plain", "hit": hit})
    d_rows = []
    for d in det:
        over = [g for g in gold if d.start < g["end"] and d.end > g["start"]]
        ok = any(g["label"] in IDENTIFIERS for g in over)
        d_rows.append({"label": d.label, "correct": ok, "text_len": d.end - d.start,
                       "gold": over[0]["label"] if over else None})
    return g_rows, d_rows


def run(models: list[Path]) -> None:
    started = time.time()
    convs = manifest.read_jsonl(DATA)
    detectors = {"rules": None}
    loaded = {}
    if models:
        from experiments.common.ner import OnnxNer
        for m in models:
            ner = OnnxNer(m, m.name)
            loaded[m.name] = ner
            detectors[f"hybrid:{m.name}"] = ner
            detectors[f"model-only:{m.name}"] = ner

    rows = []
    for c in convs:
        for text, gold, ti in units(c):
            rule_spans = detect(text)
            cache = {}
            for name, ner in detectors.items():
                if ner is None:
                    det, ms = rule_spans, None
                else:
                    if ner.name not in cache:
                        cache[ner.name] = (ner.detect(text), ner.last_ms)
                    mspans, ms = cache[ner.name]
                    det = merge(rule_spans, mspans) if name.startswith("hybrid") else mspans
                g_rows, d_rows = score_unit(text, gold, det)
                rows.append({"conv": c["id"], "turn": ti, "detector": name, "chars": len(text),
                             "ner_ms": ms, "gold": g_rows, "det": d_rows})

    out = manifest.results_dir("a-pii-redaction")
    manifest.write_jsonl_gz(out / "outputs.jsonl.gz", rows)
    manifest.write(out, experiment="A", roles={}, settings={
        "data": str(DATA), "data_sha": manifest.file_hash(DATA),
        "conversations": len(convs),
        "models": {k: {"onnx": str(v.onnx_path.name), "size_mb": round(v.size_mb, 2), "label_map": v.mapping}
                   for k, v in loaded.items()}},
        prompts=[], usage={}, started=started)
    print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", type=Path, default=[])
    run(ap.parse_args().models)
