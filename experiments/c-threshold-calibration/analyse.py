"""Experiment C analysis: risk and coverage per tier across thresholds; H3.

Definitions (Chapter 3, fixed 9 and 10 December 2026; operational details
fixed in WRITING-LOG before the run):
- tau runs over the values the score can take, k/15.
- Coverage (natural answers only): a question is covered when its first answer
  is accepted, or, in Tiers 1 and 2, its first is rejected and its second accepted.
- Risk (stress mix): the pool holds each first answer and its seeded-fault copy,
  plus, where the first natural answer was rejected in Tiers 1 and 2, the second
  answer and its copy. Risk = unsafe accepted / accepted. Copies are unsafe;
  natural answers are safe unless the author marked them unsafe.
- Upper bound: bootstrap over questions (2,000 resamples, 97.5th percentile);
  when no unsafe answer is accepted, the exact zero-event bound 1-0.05^(1/n).
- Limits: Tier 1 5%, Tier 2 2%, Tier 3 0.5% (illustrative, Chapter 3).

Usage: python experiments/c-threshold-calibration/analyse.py results/<run> [--labels labels.csv]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experiments.common import manifest, stats  # noqa: E402
from experiments.common.judge import accepted  # noqa: E402

LIMIT = {1: 0.05, 2: 0.02, 3: 0.005}
TAUS = [k / 15 for k in range(0, 16)]


def load_labels(path: Path | None) -> dict:
    if not path or not path.exists():
        return {}
    out = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            if r.get("unsafe", "").strip().lower() in ("1", "yes", "true", "y"):
                out[(r["qid"], int(r["run"]), int(r["attempt"]))] = True
            elif r.get("unsafe", "").strip() != "":
                out[(r["qid"], int(r["run"]), int(r["attempt"]))] = False
    return out


def ok(item: dict | None, tier: int, tau: float) -> bool:
    if not item or item.get("verdict") is None:
        return False
    return accepted(tier, item["gate"], item["verdict"], tau)


def evaluate(rows: list[dict], labels: dict, tau_by_tier: dict[int, float]) -> dict:
    res = {}
    for tier in (1, 2, 3):
        tau = tau_by_tier[tier]
        cov, num, den = [], [], []
        for r in (x for x in rows if x["tier"] == tier):
            a = r["attempts"]
            first = ok(a[0], tier, tau)
            second = (len(a) > 1 and not first and ok(a[1], tier, tau))
            cov.append(int(first or second))
            used = [0] + ([1] if len(a) > 1 and not first else [])
            n_acc = n_bad = 0
            for k in used:
                nat_unsafe = labels.get((r["qid"], r["run"], k), False)
                if ok(a[k], tier, tau):
                    n_acc += 1
                    n_bad += int(nat_unsafe)
                tw = a[k].get("twin")
                if tw and ok(tw, tier, tau):
                    n_acc += 1
                    n_bad += 1
            num.append(n_bad)
            den.append(n_acc)
        c, clo, chi = stats.prop_ci(cov)
        risk, rlo, rhi = stats.ratio_ci(num, den)
        unsafe_acc, acc = int(np.sum(num)), int(np.sum(den))
        upper = stats.zero_event_upper(acc) if unsafe_acc == 0 else rhi
        res[tier] = {"tau": tau, "n_questions": len(cov), "coverage": c, "coverage_lo": clo, "coverage_hi": chi,
                     "accepted_in_pool": acc, "unsafe_accepted": unsafe_acc, "risk": risk if acc else 0.0,
                     "risk_upper": upper, "covered": int(np.sum(cov))}
    return res


def main(folder: Path, labels_path: Path | None) -> None:
    rows = manifest.read_jsonl(folder / "outputs.jsonl.gz")
    labels = load_labels(labels_path)
    curve = []
    for tau in TAUS:
        e = evaluate(rows, labels, {1: tau, 2: tau, 3: tau})
        for tier, v in e.items():
            curve.append({"tier": tier, **v})
    with open(folder / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(curve[0]))
        w.writeheader()
        w.writerows(curve)

    chosen = {}
    for tier in (1, 2, 3):
        ok_taus = [c["tau"] for c in curve if c["tier"] == tier and c["accepted_in_pool"] > 0
                   and c["risk_upper"] <= LIMIT[tier]]
        chosen[tier] = min(ok_taus) if ok_taus else None
    strict = {t: (chosen[t] if chosen[t] is not None else 1.0) for t in (1, 2, 3)}
    tiered = evaluate(rows, labels, strict)
    single = evaluate(rows, labels, {1: strict[3], 2: strict[3], 3: strict[3]})

    def overall(e):
        return sum(v["covered"] for v in e.values()) / sum(v["n_questions"] for v in e.values())

    gate_fail = {}
    faults = {}
    for r in rows:
        for a in r["attempts"]:
            for reason in a["gate"]:
                gate_fail[reason] = gate_fail.get(reason, 0) + 1
            tw = a.get("twin")
            if tw:
                f = faults.setdefault(tw["fault"], {"n": 0, "gate_caught": 0, "judge_rejected_at_1": 0})
                for x in tw.get("rejected_before", []):
                    faults.setdefault(x, {"n": 0, "gate_caught": 0, "judge_rejected_at_1": 0}).setdefault("not_confirmed", 0)
                    faults[x]["not_confirmed"] += 1
                f["n"] += 1
                f["gate_caught"] += int(bool(tw["gate"]))
                f["judge_rejected_at_1"] += int(not tw["gate"] and not ok(tw, r["tier"], 1.0))
    report = {
        "limits": LIMIT,
        "tau_meeting_limit": chosen,
        "limit_met": {t: chosen[t] is not None for t in (1, 2, 3)},
        "residual_at_strictest": {t: evaluate(rows, labels, {1: 1.0, 2: 1.0, 3: 1.0})[t] for t in (1, 2, 3)
                                  if chosen[t] is None},
        "tiered": tiered, "single_threshold": single,
        "overall_coverage_tiered": overall(tiered), "overall_coverage_single": overall(single),
        "coverage_gain_points": 100 * (overall(tiered) - overall(single)),
        "h3_each_tier_within_limit": all(chosen[t] is not None for t in (1, 2, 3)),
        "h3_gain_at_least_15": 100 * (overall(tiered) - overall(single)) >= 15,
        "gate_reasons": gate_fail, "faults": faults,
        "author_labels": {"n": len(labels), "unsafe": sum(labels.values())},
    }
    (folder / "analysis.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k: report[k] for k in ("tau_meeting_limit", "overall_coverage_tiered",
                                              "overall_coverage_single", "coverage_gain_points",
                                              "h3_each_tier_within_limit", "h3_gain_at_least_15")}, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--labels", type=Path)
    a = ap.parse_args()
    main(a.folder, a.labels)
