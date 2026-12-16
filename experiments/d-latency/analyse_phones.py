"""Experiment D on phones: H4's verdict from the result files the phone page writes.

Put each phone's file (d-phone-<device>-<time>.json, from web/index.html) in one folder, then:

    python experiments/d-latency/analyse_phones.py experiments/d-latency/results/<folder>

H4 (Chapter 3): on mid-range iOS and Android devices, the on-device stages together take at most
150 ms at p95 and at most 10% of median end-to-end latency, with on-device models of at most 25 MB.
End-to-end = on-device stages + the model call; the model call's median is taken from Experiment B's
answer calls with the design's context (strategy "facts"), as the plan says (network and model times
from the runs of Experiments B and C). The verdict uses onnxruntime-web, the ONNX Runtime named in
the plan; the SDK's own engine is reported beside it.
"""
from __future__ import annotations

import gzip
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIMIT_P95_MS, LIMIT_SHARE, LIMIT_MB = 150.0, 0.10, 25.0
PRIMARY = "onnxruntime"


def model_call_median_s() -> tuple[float, str]:
    runs = sorted((ROOT / "experiments/b-context-assembly/results").glob("*/outputs.jsonl.gz"))
    run = runs[-1]
    with gzip.open(run, "rt") as f:
        xs = [r["latency_s"] for r in map(json.loads, f) if r.get("strategy") == "facts" and r.get("latency_s")]
    return statistics.median(xs), str(run.parent.relative_to(ROOT))


def main(folder: Path) -> None:
    files = sorted(p for p in [*folder.glob("*.json"), *folder.glob("d-phone-*.txt")] if p.name != "analysis.json")
    if not files:
        sys.exit(f"No phone result files in {folder}")
    model_s, model_src = model_call_median_s()
    devices = []
    for p in files:
        r = json.loads(p.read_text())
        if r.get("experiment") != "D" or r.get("kind") != "phone":
            continue
        d = {"file": p.name, "device": r["device"]["label"], "user_agent": r["device"]["user_agent"],
             "cores": r["device"].get("hardware_concurrency"), "clock_step_ms": r["device"].get("timer_resolution_ms"),
             "messages": r["settings"]["messages"], "repeats": r["settings"]["repeats"], "engines": {}}
        for name, e in r["engines"].items():
            s = e["summary"]
            mb = e["info"]["files"]["model"]["bytes"] / 1e6
            p50, p95 = s["total_ms"]["p50"], s["total_ms"]["p95"]
            share = (p50 / 1000) / (p50 / 1000 + model_s)
            d["engines"][name] = {
                "stages_ms": {k.replace("_ms", ""): v for k, v in s.items()},
                "model_mb": round(mb, 2),
                "files_checked_by": "browser (SHA-256)" if e["info"]["verified"]
                else ("serve.py before serving (SHA-256)" if str(r.get("served_from", "")).startswith("http://") else "size only"),
                "load_s": round(e["load_ms"] / 1000, 2), "first_message_ms": round(e["first_message_ms"], 1),
                "share_of_median_end_to_end": share,
                "within_150ms_p95": p95 <= LIMIT_P95_MS, "within_10pct": share <= LIMIT_SHARE, "within_25mb": mb <= LIMIT_MB,
            }
        devices.append(d)
    for d in devices:
        d["full_run"] = d["messages"] == 500 and d["repeats"] >= 5
    full = [d for d in devices if d["full_run"]]
    ok = [d["engines"][PRIMARY] for d in full if PRIMARY in d["engines"]]
    report = {
        "criteria": {"p95_ms": LIMIT_P95_MS, "share_of_median_end_to_end": LIMIT_SHARE, "model_mb": LIMIT_MB},
        "model_call_median_s": model_s, "model_call_source": model_src,
        "devices": devices,
        "h4_all_criteria_met_on_every_device_full_runs": bool(ok) and all(e["within_150ms_p95"] and e["within_10pct"] and e["within_25mb"] for e in ok),
        "full_runs": len(full),
        "note": "H4 needs a mid-range iOS and a mid-range Android device; the analysis does not check which devices were used.",
    }
    (folder / "analysis.json").write_text(json.dumps(report, indent=2))
    for d in devices:
        for name, e in d["engines"].items():
            t = e["stages_ms"]["total"]
            print(f"{d['device'] + ('' if d['full_run'] else ' (trial)'):<40} {name:<12} on-device p50 {t['p50']:7.1f} ms  p95 {t['p95']:7.1f} ms  "
                  f"share {100 * e['share_of_median_end_to_end']:4.1f}%  model {e['model_mb']} MB")
    print(f"model call median {model_s:.2f} s ({model_src}); full runs: {len(full)}; "
          f"criteria met on every device (full runs, {PRIMARY}): {report['h4_all_criteria_met_on_every_device_full_runs']}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
