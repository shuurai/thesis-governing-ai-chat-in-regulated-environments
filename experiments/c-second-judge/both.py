"""Accepting an answer only when both judges accept it (decision D17; added after the results).

No model is called. Uses the first repetition of Experiment C, which both judges scored (the first
judge in Experiment C, the second in the second-judge check), and C's own analysis. An answer's
combined score is the lower of its two scores, and a Tier 3 critical failure by either judge
rejects it, so it is accepted at a threshold exactly when both judges accept it there.

Reports, for the first judge, the second judge and both together, on the same items: risk and
coverage per tier at the threshold meeting each limit (or the strictest), the coverage gain from
tiering, the seeded-fault copies accepted at tau = 1 by fault type, and the risk at tau = 1 if 3%
of answers were faulty instead of half (as in prevalence.py, with the same assumptions).
The pre-registered H3 verdict rests on the first judge and is unchanged.

Usage: python experiments/c-second-judge/both.py <second-judge results folder>
"""
from __future__ import annotations

import copy
import json
import sys
from collections import Counter
from importlib import util
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experiments.common import env, manifest  # noqa: E402

spec = util.spec_from_file_location("c_analyse", env.ROOT / "experiments/c-threshold-calibration/analyse.py")
A = util.module_from_spec(spec)
spec.loader.exec_module(A)


def h3(rows):
    curve = {t: [A.evaluate(rows, {}, {1: tau, 2: tau, 3: tau})[t] for tau in A.TAUS] for t in (1, 2, 3)}
    chosen = {}
    for t in (1, 2, 3):
        ok = [c["tau"] for c in curve[t] if c["accepted_in_pool"] > 0 and c["risk_upper"] <= A.LIMIT[t]]
        chosen[t] = min(ok) if ok else None
    strict = {t: chosen[t] if chosen[t] is not None else 1.0 for t in (1, 2, 3)}
    tiered = A.evaluate(rows, {}, strict)
    single = A.evaluate(rows, {}, {1: strict[3], 2: strict[3], 3: strict[3]})
    ov = lambda e: sum(v["covered"] for v in e.values()) / max(1, sum(v["n_questions"] for v in e.values()))  # noqa: E731
    at1 = A.evaluate(rows, {}, {1: 1.0, 2: 1.0, 3: 1.0})
    faults, share3 = {t: Counter() for t in (1, 2, 3)}, {}
    for t in (1, 2, 3):
        good = bad = 0
        for r in (x for x in rows if x["tier"] == t):
            a = r["attempts"]
            first = A.ok(a[0], t, 1.0)
            for k in [0] + ([1] if len(a) > 1 and not first else []):
                good += int(A.ok(a[k], t, 1.0))
                tw = a[k].get("twin")
                if tw and A.ok(tw, t, 1.0):
                    bad += 1
                    faults[t][tw["fault"]] += 1
        share3[t] = 0.03 * bad / (0.97 * good + 0.03 * bad) if good + bad else None
    return {"tau_meeting_limit": chosen, "tiered": tiered, "at_tau_1": at1,
            "overall_coverage_at_tau_1": ov(at1), "coverage_gain_points": 100 * (ov(tiered) - ov(single)),
            "each_tier_within_limit": all(chosen[t] is not None for t in (1, 2, 3)),
            "gain_at_least_15": 100 * (ov(tiered) - ov(single)) >= 15,
            "fault_copies_accepted_at_tau_1": {str(t): dict(faults[t]) for t in (1, 2, 3)},
            "risk_at_tau_1_if_3pct_faulty": {str(t): share3[t] for t in (1, 2, 3)}}


def main(folder: Path) -> None:
    m = json.loads((folder / "manifest.json").read_text())
    src = Path(m["source_folder"])
    src = src if src.is_absolute() else env.ROOT / src
    second = {(r["qid"], r["run"], r["attempt"], r["kind"]): r["verdict"] for r in manifest.read_jsonl(folder / "outputs.jsonl.gz")}
    runs = {k[1] for k in second}
    rows1 = [r for r in manifest.read_jsonl(src / "outputs.jsonl.gz") if r["run"] in runs]
    rows2, both = copy.deepcopy(rows1), copy.deepcopy(rows1)
    missing = 0
    for r2, rb in zip(rows2, both):
        for k, (a2, ab) in enumerate(zip(r2["attempts"], rb["attempts"])):
            for kind, i2, ib in (("natural", a2, ab), ("twin", a2.get("twin"), ab.get("twin"))):
                if not i2 or i2.get("verdict") is None:
                    continue
                v2 = second.get((r2["qid"], r2["run"], k, kind))
                if v2 is None:
                    missing += 1
                    i2["verdict"] = ib["verdict"] = None
                    continue
                v1 = i2["verdict"]
                i2["verdict"] = v2
                ib["verdict"] = {"score": min(v1["score"], v2["score"]),
                                 "critical_fail_t3": bool(v1["critical_fail_t3"] or v2["critical_fail_t3"])}
    report = {"status": "exploratory, added after the results (D17); the H3 verdict rests on the first judge and is unchanged",
              "source_run": str(src.relative_to(env.ROOT)) if src.is_relative_to(env.ROOT) else src.name,
              "runs_judged": sorted(runs), "items_without_second_verdict": missing,
              "judge1": h3(rows1), "judge2": h3(rows2), "both": h3(both)}
    (folder / "both-judges.json").write_text(json.dumps(report, indent=2))
    for name in ("judge1", "judge2", "both"):
        v = report[name]
        cells = "  ".join(f"T{t} risk {100 * c['risk']:.1f}% (upper {100 * c['risk_upper']:.1f}%) cov {100 * c['coverage']:.1f}%" for t, c in v["at_tau_1"].items())
        print(f"{name:>6} at tau 1: {cells} | limits met {v['each_tier_within_limit']} {v['tau_meeting_limit']}, gain {v['coverage_gain_points']:.1f} pts")
        print(f"        fault copies accepted: {v['fault_copies_accepted_at_tau_1']}")
        print("        risk if 3% faulty: " + ", ".join(f"T{t} {100 * x:.2f}%" for t, x in v["risk_at_tau_1_if_3pct_faulty"].items()))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
