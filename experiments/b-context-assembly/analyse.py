"""Experiment B analysis: success and conversational tokens per strategy and
length; H1 (Chapter 3, revised 10 December 2026), verdict at 80 messages:
- facts within 5 points of full history: lower bound of the 95% interval of
  the paired difference (facts - full) >= -0.05;
- facts at least 15 points above recent turns only (point estimate);
- facts' mean conversational tokens <= 50% of full history's.

Usage: python experiments/b-context-assembly/analyse.py results/<run>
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

VERDICT_LENGTH = 80


def main(folder: Path) -> None:
    rows = manifest.read_jsonl(folder / "outputs.jsonl.gz")
    lengths = sorted({r["length"] for r in rows})
    groups = defaultdict(list)
    for r in rows:
        for loc in ("all", r["fact_location"]):
            groups[(r["length"], loc, r["strategy"])].append(r)
    table = []
    for (L, loc, strat), rs in sorted(groups.items()):
        s, lo, hi = stats.prop_ci([r["success"] for r in rs])
        table.append({"length": L, "fact_location": loc, "strategy": strat, "n": len(rs),
                      "success": s, "lo": lo, "hi": hi,
                      "contradicts": float(np.mean([r["contradicts"] for r in rs])),
                      "conv_tokens_mean": float(np.mean([r["conv_tokens"] for r in rs])),
                      "messages_sent_mean": float(np.mean([r["messages_sent"] for r in rs])),
                      "fact_message_sent_share": float(np.mean([r.get("fact_message_sent", False) for r in rs]))})
    with open(folder / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)

    def paired(L, a, b):
        d = defaultdict(dict)
        for r in rows:
            if r["length"] == L:
                d[(r["id"], r["run"])][r["strategy"]] = float(r["success"])
        p = [(v[a], v[b]) for v in d.values() if a in v and b in v]
        return stats.diff_ci([x[0] for x in p], [x[1] for x in p])

    t = {(x["length"], x["strategy"]): x for x in table if x["fact_location"] == "all"}
    per_length = {}
    for L in lengths:
        full_tok = t[(L, "full")]["conv_tokens_mean"]
        per_length[L] = {
            "facts_minus_full": paired(L, "facts", "full"),
            "facts_minus_recent": paired(L, "facts", "recent"),
            "matched_minus_all_items": paired(L, "facts_matched", "facts"),
            "token_ratio_facts_to_full": t[(L, "facts")]["conv_tokens_mean"] / full_tok if full_tok else None,
        }
    v = per_length.get(VERDICT_LENGTH)
    upd = [r["update_usage"] for r in rows if r["update_usage"]]
    report = {
        "table": table, "per_length": per_length,
        "summary_update_calls_mean": float(np.mean([u["calls"] for u in upd])) if upd else None,
        "summary_update_prompt_tokens_mean": float(np.mean([u["prompt_tokens"] for u in upd])) if upd else None,
        "h1_verdict_length": VERDICT_LENGTH,
        "h1_within_5_of_full": v["facts_minus_full"][1] >= -0.05 if v else None,
        "h1_15_above_recent": v["facts_minus_recent"][0] >= 0.15 if v else None,
        "h1_tokens_at_most_half": (v["token_ratio_facts_to_full"] or 1) <= 0.5 if v else None,
    }
    (folder / "analysis.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k: v for k, v in report.items() if k != "table"}, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
