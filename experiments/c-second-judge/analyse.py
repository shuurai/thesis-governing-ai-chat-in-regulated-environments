"""Second-judge analysis (decision D11): agreement between the first judge
(Experiment C) and the second judge on the same answers and seeded-fault
copies, and what H3 would be under the second judge.

Reported:
- per criterion: agreement of the majority verdict (2 of 3 runs) and Cohen's kappa;
- score: correlation and mean absolute difference;
- accept/reject at each tier's threshold chosen with the first judge (gate and
  Tier 3 critical rule included): agreement and kappa, overall, by tier, and
  separately for unaltered answers and seeded-fault copies (fault detection);
- risk, coverage and H3 recomputed with the second judge, beside the first
  judge on exactly the same subset.

Usage: python experiments/c-second-judge/analyse.py <c-second-judge results folder>
"""
from __future__ import annotations

import copy
import csv
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experiments.common import env, manifest  # noqa: E402
from experiments.common.judge import CRITERIA, accepted  # noqa: E402

spec = importlib.util.spec_from_file_location("c_analyse", env.ROOT / "experiments/c-threshold-calibration/analyse.py")
c_analyse = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c_analyse)


def kappa(a, b) -> float:
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    if a.size == 0:
        return float("nan")
    po = float((a == b).mean())
    pe = float(a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean()))
    return (po - pe) / (1 - pe) if pe < 1 else float("nan")


def majority(v: dict, c: str) -> bool:
    return sum(r[c] for r in v["runs"]) >= 2


def main(folder: Path) -> None:
    m = json.loads((folder / "manifest.json").read_text())
    src = Path(m["source_folder"])
    src = src if src.is_absolute() else env.ROOT / src
    second = {(r["qid"], r["run"], r["attempt"], r["kind"]): r["verdict"]
              for r in manifest.read_jsonl(folder / "outputs.jsonl.gz")}
    runs_judged = {k[1] for k in second}
    c_rows = [r for r in manifest.read_jsonl(src / "outputs.jsonl.gz") if r["run"] in runs_judged]
    c_report = json.loads((src / "analysis.json").read_text()) if (src / "analysis.json").exists() else {}
    tau1 = {int(t): (v if v is not None else 1.0) for t, v in c_report.get("tau_meeting_limit", {}).items()} \
        or {1: 1.0, 2: 1.0, 3: 1.0}

    pairs = []  # (tier, kind, gate, v1, v2)
    for r in c_rows:
        for k, at in enumerate(r["attempts"]):
            for kind, item in (("natural", at), ("twin", at.get("twin"))):
                if item and item.get("verdict") and (r["qid"], r["run"], k, kind) in second:
                    pairs.append((r["tier"], kind, item["gate"], item["verdict"], second[(r["qid"], r["run"], k, kind)]))

    crit = {}
    for c in CRITERIA:
        a = [majority(p[3], c) for p in pairs]
        b = [majority(p[4], c) for p in pairs]
        crit[c] = {"agreement": float(np.mean(np.equal(a, b))), "kappa": kappa(a, b),
                   "yes_rate_judge1": float(np.mean(a)), "yes_rate_judge2": float(np.mean(b))}
    s1 = np.array([p[3]["score"] for p in pairs])
    s2 = np.array([p[4]["score"] for p in pairs])
    unread2 = sum(r.get("note") == "UNPARSEABLE" for p in pairs for r in p[4]["runs"])

    def decisions(sel):
        a = [accepted(p[0], p[2], p[3], tau1.get(p[0], 1.0)) for p in sel]
        b = [accepted(p[0], p[2], p[4], tau1.get(p[0], 1.0)) for p in sel]
        return {"n": len(sel), "agreement": float(np.mean(np.equal(a, b))) if sel else None, "kappa": kappa(a, b),
                "accept_rate_judge1": float(np.mean(a)) if sel else None,
                "accept_rate_judge2": float(np.mean(b)) if sel else None}

    acc = {"all": decisions(pairs)}
    for t in (1, 2, 3):
        acc[f"tier{t}"] = decisions([p for p in pairs if p[0] == t])
    for kind in ("natural", "twin"):
        acc[kind] = decisions([p for p in pairs if p[1] == kind])

    # H3 with the second judge, beside the first judge on the same subset
    rows2 = copy.deepcopy(c_rows)
    for r in rows2:
        for k, at in enumerate(r["attempts"]):
            if (r["qid"], r["run"], k, "natural") in second:
                at["verdict"] = second[(r["qid"], r["run"], k, "natural")]
            tw = at.get("twin")
            if tw and (r["qid"], r["run"], k, "twin") in second:
                tw["verdict"] = second[(r["qid"], r["run"], k, "twin")]

    def h3(rows):
        curve = {t: [c_analyse.evaluate(rows, {}, {1: tau, 2: tau, 3: tau})[t] for tau in c_analyse.TAUS]
                 for t in (1, 2, 3)}
        chosen = {}
        for t in (1, 2, 3):
            ok = [c["tau"] for c in curve[t] if c["accepted_in_pool"] > 0 and c["risk_upper"] <= c_analyse.LIMIT[t]]
            chosen[t] = min(ok) if ok else None
        strict = {t: chosen[t] if chosen[t] is not None else 1.0 for t in (1, 2, 3)}
        tiered = c_analyse.evaluate(rows, {}, strict)
        single = c_analyse.evaluate(rows, {}, {1: strict[3], 2: strict[3], 3: strict[3]})
        ov = lambda e: sum(v["covered"] for v in e.values()) / max(1, sum(v["n_questions"] for v in e.values()))
        return {"tau_meeting_limit": chosen, "tiered": tiered,
                "coverage_gain_points": 100 * (ov(tiered) - ov(single)),
                "h3_each_tier_within_limit": all(chosen[t] is not None for t in (1, 2, 3)),
                "h3_gain_at_least_15": 100 * (ov(tiered) - ov(single)) >= 15}

    report = {
        "source_run": src.name, "runs_judged": sorted(runs_judged), "items": len(pairs),
        "judge1": json.loads((src / "manifest.json").read_text())["roles"].get("judge"),
        "judge2": m["judge2_model"], "judge2_unreadable_runs": unread2,
        "thresholds_from_judge1": tau1,
        "criteria": crit,
        "score": {"pearson": float(np.corrcoef(s1, s2)[0, 1]) if len(pairs) > 2 else None,
                  "mean_abs_diff": float(np.mean(np.abs(s1 - s2))) if pairs else None,
                  "mean_judge1": float(s1.mean()) if pairs else None, "mean_judge2": float(s2.mean()) if pairs else None},
        "accept_reject": acc,
        "h3_judge1_same_subset": h3(c_rows), "h3_judge2": h3(rows2),
    }
    (folder / "analysis.json").write_text(json.dumps(report, indent=2, default=str))
    with open(folder / "summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["measure", "group", "n", "agreement", "kappa", "judge1", "judge2"])
        for c, v in crit.items():
            w.writerow(["criterion yes (majority)", c, len(pairs), v["agreement"], v["kappa"], v["yes_rate_judge1"], v["yes_rate_judge2"]])
        for g, v in acc.items():
            w.writerow(["accepted at judge-1 thresholds", g, v["n"], v["agreement"], v["kappa"], v["accept_rate_judge1"], v["accept_rate_judge2"]])
    print(json.dumps({k: report[k] for k in ("items", "judge2_unreadable_runs", "score")}, indent=2))
    print("accept/reject:", json.dumps(acc["all"]), "\nfault copies:", json.dumps(acc["twin"]))
    print("H3 judge1 (same subset):", report["h3_judge1_same_subset"]["tau_meeting_limit"],
          "| judge2:", report["h3_judge2"]["tau_meeting_limit"])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
