"""Experiment E analysis: success and exposure by condition and kind; H2b.

H2b (Chapter 3), as operationalised before the run:
- show-only: system actions expose zero identifiers, and their success is no
  more than 5 points below model-executed tools with reduced results;
- reason-over-data: reduced results cut identifiers reaching the model by at
  least 80% against full results, with success no more than 10 points lower.
Point estimates decide; 95% bootstrap intervals are reported alongside.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experiments.common import manifest, stats  # noqa: E402


def main(folder: Path) -> None:
    rows = manifest.read_jsonl(folder / "outputs.jsonl.gz")
    g = defaultdict(list)
    for r in rows:
        g[(r["kind"], r["condition"])].append(r)
    table = []
    for (kind, cond), rs in sorted(g.items()):
        s, slo, shi = stats.prop_ci([r["success"] for r in rs])
        e = np.array([r["n_exposed"] for r in rs], float)
        table.append({"kind": kind, "condition": cond, "n": len(rs), "success": s, "success_lo": slo,
                      "success_hi": shi, "mean_exposed": float(e.mean()), "share_zero_exposed": float((e == 0).mean()),
                      "tool_used_share": float(np.mean([bool(r["tools"]) for r in rs]))})
    with open(folder / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)
    t = {(x["kind"], x["condition"]): x for x in table}

    def paired(kind, a, b, key):
        by = defaultdict(dict)
        for r in rows:
            if r["kind"] == kind and r["condition"] in (a, b):
                by[(r["id"], r["run"])][r["condition"]] = float(r[key])
        pairs = [(v[a], v[b]) for v in by.values() if a in v and b in v]
        return stats.diff_ci([p[0] for p in pairs], [p[1] for p in pairs])

    show_sys, show_red = t[("show", "system_action")], t[("show", "tool_reduced")]
    rea_red, rea_full = t[("reason", "tool_reduced")], t[("reason", "tool_full")]
    cut = 1 - rea_red["mean_exposed"] / rea_full["mean_exposed"] if rea_full["mean_exposed"] else float("nan")
    report = {
        "table": table,
        "show_system_total_exposed": sum(r["n_exposed"] for r in g[("show", "system_action")]),
        "show_success_diff_system_minus_reduced": paired("show", "system_action", "tool_reduced", "success"),
        "show_success_diff_system_minus_full": paired("show", "system_action", "tool_full", "success"),
        "reason_exposure_cut": cut,
        "reason_success_diff_reduced_minus_full": paired("reason", "tool_reduced", "tool_full", "success"),
        "h2b_show_zero_exposure": sum(r["n_exposed"] for r in g[("show", "system_action")]) == 0,
        "h2b_show_within_5": (show_sys["success"] - show_red["success"]) >= -0.05,
        "h2b_reason_cut_80": cut >= 0.80,
        "h2b_reason_within_10": (rea_red["success"] - rea_full["success"]) >= -0.10,
        "exposed_by_field": {c: dict(sorted(defaultdict(int, {}).items())) for c in ()},
    }
    fields = defaultdict(lambda: defaultdict(int))
    for r in rows:
        for k in r["exposed"]:
            fields[r["condition"]][k.split("_")[0] if k.startswith("claim_no") else k] += 1
    report["exposed_by_field"] = {c: dict(v) for c, v in fields.items()}
    (folder / "analysis.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k: v for k, v in report.items() if k.startswith("h2b") or k == "reason_exposure_cut"}, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
