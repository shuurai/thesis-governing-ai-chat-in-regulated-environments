"""Experiment B analysis: success and token cost per strategy; H1 (usefulness part).

H1 criterion: facts (iii) success no more than 5 points below full history,
judged on the lower bound of the 95% interval of the paired difference
(facts - full >= -0.05), at no more than 50% of full history's prompt tokens.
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
    by = defaultdict(list)
    for r in rows:
        by[r["strategy"]].append(r)
        by[(r["strategy"], r["fact_location"])].append(r)
    table = []
    for key, rs in by.items():
        s, lo, hi = stats.prop_ci([r["success"] for r in rs])
        strategy, loc = (key, "all") if isinstance(key, str) else key
        table.append({"strategy": strategy, "fact_location": loc, "n": len(rs), "success": s, "lo": lo, "hi": hi,
                      "contradicts": float(np.mean([r["contradicts"] for r in rs])),
                      "prompt_tokens_mean": float(np.mean([r["prompt_tokens"] for r in rs]))})
    table.sort(key=lambda x: (x["fact_location"], x["strategy"]))
    with open(folder / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)

    def paired(a, b, key="success"):
        d = defaultdict(dict)
        for r in rows:
            d[(r["id"], r["run"])][r["strategy"]] = float(r[key])
        p = [(v[a], v[b]) for v in d.values() if a in v and b in v]
        return stats.diff_ci([x[0] for x in p], [x[1] for x in p])

    t = {x["strategy"]: x for x in table if x["fact_location"] == "all"}
    diff = paired("facts", "full")
    ratio = t["facts"]["prompt_tokens_mean"] / t["full"]["prompt_tokens_mean"]
    upd = [r["update_usage"] for r in rows if r["update_usage"]]
    report = {
        "table": table,
        "facts_minus_full": diff, "facts_minus_recent": paired("facts", "recent"),
        "matched_minus_all_items": paired("facts_matched", "facts"),
        "token_ratio_facts_to_full": ratio,
        "summary_update_calls_mean": float(np.mean([u["calls"] for u in upd])) if upd else None,
        "summary_update_prompt_tokens_mean": float(np.mean([u["prompt_tokens"] for u in upd])) if upd else None,
        "h1_within_5_points": diff[1] >= -0.05,
        "h1_tokens_at_most_half": ratio <= 0.5,
    }
    (folder / "analysis.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k: v for k, v in report.items() if k != "table"}, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
