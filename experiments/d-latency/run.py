"""Experiment D (proxy): time of each on-device stage on a desktop CPU.

Decision D5 (WRITING-LOG 2026-12-10): phones are measured later with a harness
the author runs; this proxy runs the same stages on one CPU thread, so results
are indicative only. Stages per message:
  normalise+rules  the rule layer (normalisation, patterns, check digits)
  ner              the NER model in its published ONNX form (if given)
  merge+tokenise   merging spans and writing typed surrogates
  assemble         building the context (recent turns, summary, items) as sent
  restore          filling slots and surrogates in a reply
End-to-end time is taken from the model latencies recorded in Experiments B and C.

Usage: python experiments/d-latency/run.py [--models models/x ...] [--n 500] [--repeat 5]
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experiments.common import manifest, stats  # noqa: E402
from experiments.common.env import ROOT  # noqa: E402
from experiments.common.kb import KB  # noqa: E402
from experiments.common.rules import detect, merge, redact  # noqa: E402

DATA = Path(os.environ.get("EXP_DATA", ROOT / "experiments" / "data" / "conversations.jsonl"))


def ms(f, *a):
    t0 = time.perf_counter()
    out = f(*a)
    return out, (time.perf_counter() - t0) * 1000


def main(models: list[Path], n: int, repeat: int, seed: int) -> None:
    started = time.time()
    convs = manifest.read_jsonl(DATA)
    msgs = [t for c in convs for t in c["turns"]]
    random.Random(seed).shuffle(msgs)
    msgs = msgs[:n]
    kb = KB.load()
    ners = []
    if models:
        from experiments.common.ner import OnnxNer
        ners = [OnnxNer(m, m.name, threads=1) for m in models]
    reply = "Physiotherapy is covered up to {{fact:physio_limit}} a year, [NAME_1]; you have {{fact:physio_wait}} to wait."
    vault = {"[NAME_1]": "Chan Tai Man"}
    rows = []
    for ner in [None] + ners:
        for r in range(repeat):
            for i, text in enumerate(msgs):
                rule_spans, t_rules = ms(detect, text)
                t_ner = 0.0
                spans = rule_spans
                if ner:
                    mspans, t_ner = ms(ner.detect, text)
                    spans = merge(rule_spans, mspans)
                red, t_tok = ms(redact, text, spans)
                recent = msgs[max(0, i - 10):i]
                _, t_asm = ms(lambda: json.dumps({"recent": recent, "summary": "x" * 1000, "items": ["a"] * 5,
                                                  "message": red}))
                def restore():
                    s = kb.render(reply)
                    for k, v in vault.items():
                        s = s.replace(k, v)
                    return s
                _, t_res = ms(restore)
                rows.append({"detector": ner.name if ner else "rules", "repeat": r, "chars": len(text),
                             "rules_ms": t_rules, "ner_ms": t_ner, "tokenise_ms": t_tok, "assemble_ms": t_asm,
                             "restore_ms": t_res,
                             "total_ms": t_rules + t_ner + t_tok + t_asm + t_res})
    out = manifest.results_dir("d-latency")
    manifest.write_jsonl_gz(out / "outputs.jsonl.gz", rows)
    summary = {}
    for det in sorted({r["detector"] for r in rows}):
        rs = [r for r in rows if r["detector"] == det and r["repeat"] > 0]  # first pass is warm-up
        summary[det] = {k: {"p50": stats.percentile([r[k] for r in rs], 50),
                            "p95": stats.percentile([r[k] for r in rs], 95)}
                        for k in ("rules_ms", "ner_ms", "tokenise_ms", "assemble_ms", "restore_ms", "total_ms")}
    (out / "analysis.json").write_text(json.dumps(summary, indent=2))
    manifest.write(out, experiment="D-proxy", roles={}, settings={
        "messages": len(msgs), "repeat": repeat, "seed": seed, "threads": 1,
        "cpu": platform.processor() or platform.machine(),
        "models": {n.name: {"onnx": n.onnx_path.name, "size_mb": round(n.size_mb, 2)} for n in ners}},
        prompts=[], usage={}, started=started)
    print(json.dumps(summary, indent=2))
    print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", type=Path, default=[])
    ap.add_argument("--n", type=int, default=500)
    ap.add_argument("--repeat", type=int, default=5)
    ap.add_argument("--seed", type=int, default=20261210)
    a = ap.parse_args()
    main(a.models, a.n, a.repeat, a.seed)
