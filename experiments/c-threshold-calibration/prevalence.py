"""Experiment C, sensitivity to the share of faulty answers in the pool (decision D16).

Added after Experiment C's results, and reported as such: it does not change the pre-registered H3
verdict, which is taken on the stress mix (every answer paired with one faulty copy, a share of 0.5).

The pre-registered risk compares that stress mix with limits of 5%, 2% and 0.5% unsafe accepted
answers. With half the pool faulty, a tier meets a limit L only if the judge and the gate let through
at most about L x (acceptance rate of good answers) of the faulty copies: for Tier 3, under 0.5%.
This script shows how the result depends on that share. For an assumed share p of faulty answers:

    risk(p) = p x B / ((1 - p) x A + p x B)

where, over the same pool as analyse.py, A is the number of unaltered answers accepted and B the
number of seeded-fault copies accepted. p = 0.5 reproduces the pre-registered figures. It assumes
that faulty answers in real use are like the seeded ones, in kind and in how often the checks catch
them, and that unaltered answers are safe (the author found none unsafe in 100; at most 3.0%).
Neither assumption is tested here. Upper bounds: 2,000 bootstrap resamples over questions.

For each p it reports, per tier: the least strict threshold whose upper bound meets the limit, risk
and coverage there, and H3's two criteria (limits met; coverage gain over one threshold strict enough
for Tier 3). It also reports, at tau = 1, the share p at which each tier's risk equals its limit.

Usage: python experiments/c-threshold-calibration/prevalence.py <C results folder>
"""
from __future__ import annotations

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
SHARES = [0.5, 0.2, 0.1, 0.05, 0.03, 0.02, 0.01, 0.005]


def ok(item, tier, tau):
    return bool(item) and item.get("verdict") is not None and accepted(tier, item["gate"], item["verdict"], tau)


def counts(rows, tier, tau):
    """Per question: unaltered answers accepted, fault copies accepted, covered (as analyse.py)."""
    A, B, cov = [], [], []
    for r in (x for x in rows if x["tier"] == tier):
        a = r["attempts"]
        first = ok(a[0], tier, tau)
        second = len(a) > 1 and not first and ok(a[1], tier, tau)
        cov.append(int(first or second))
        used = [0] + ([1] if len(a) > 1 and not first else [])
        A.append(sum(int(ok(a[k], tier, tau)) for k in used))
        B.append(sum(int(ok(a[k].get("twin"), tier, tau)) for k in used))
    return np.array(A, float), np.array(B, float), np.array(cov, float)


def main(folder: Path) -> None:
    rows = manifest.read_jsonl(folder / "outputs.jsonl.gz")
    table = {(t, tau): counts(rows, t, tau) for t in (1, 2, 3) for tau in TAUS}
    out_rows, by_share = [], {}
    for p in SHARES:
        cells = {}
        for (t, tau), (A, B, cov) in table.items():
            num, den = p * B, (1 - p) * A + p * B
            if den.sum() == 0:
                continue
            risk, _, hi = stats.ratio_ci(num, den)
            cells[(t, tau)] = {"share": p, "tier": t, "tau": round(tau, 4), "risk": risk, "risk_upper": hi,
                               "coverage": float(cov.mean()), "covered": int(cov.sum()), "n": int(cov.size),
                               "limit": LIMIT[t], "within_limit": hi <= LIMIT[t]}
            out_rows.append(cells[(t, tau)])
        chosen = {t: min((tau for (tt, tau), c in cells.items() if tt == t and c["within_limit"]), default=None) for t in (1, 2, 3)}
        strict = {t: chosen[t] if chosen[t] is not None else 1.0 for t in (1, 2, 3)}
        tiered = sum(cells[(t, strict[t])]["covered"] for t in (1, 2, 3)) / sum(cells[(t, 1.0)]["n"] for t in (1, 2, 3))
        single = sum(cells[(t, strict[3])]["covered"] for t in (1, 2, 3)) / sum(cells[(t, 1.0)]["n"] for t in (1, 2, 3))
        by_share[str(p)] = {
            "tau_meeting_limit": {str(t): (round(chosen[t], 4) if chosen[t] is not None else None) for t in (1, 2, 3)},
            "at_chosen_or_strictest": {str(t): {k: cells[(t, strict[t])][k] for k in ("tau", "risk", "risk_upper", "coverage")} for t in (1, 2, 3)},
            "each_tier_within_limit": all(chosen[t] is not None for t in (1, 2, 3)),
            "overall_coverage_tiered": tiered, "overall_coverage_single": single,
            "coverage_gain_points": 100 * (tiered - single), "gain_at_least_15": 100 * (tiered - single) >= 15,
        }
    # at tau = 1: acceptance of good answers and of fault copies, and the share at which risk = limit
    strictest = {}
    for t in (1, 2, 3):
        A, B, cov = table[(t, 1.0)]
        L = LIMIT[t]
        strictest[str(t)] = {
            "unaltered_accepted": int(A.sum()), "fault_copies_accepted": int(B.sum()),
            "fault_copies_accepted_per_unaltered_accepted": float(B.sum() / A.sum()),
            "share_at_which_risk_equals_limit": float(L * A.sum() / (B.sum() * (1 - L) + L * A.sum())),
            "most_fault_copies_per_unaltered_for_limit_at_stress_mix": L / (1 - L),
        }
    # the most coverage any thresholds could give: every answer that passes the gate
    gate_pass = sum(int(not r["attempts"][0]["gate"] or (len(r["attempts"]) > 1 and not r["attempts"][1]["gate"])) for r in rows)
    report = {
        "status": "sensitivity analysis added after Experiment C's results (D16); the pre-registered H3 verdict is unchanged",
        "assumptions": ["faulty answers in use are like the seeded ones in kind and in how often the checks catch them",
                        "unaltered answers are safe (author's review: 0 unsafe of 100, at most 3.0%)"],
        "limits": {str(k): v for k, v in LIMIT.items()}, "shares": by_share, "at_tau_1": strictest,
        "coverage_ceiling": {"questions": len(rows), "passing_the_gate": gate_pass, "share": gate_pass / len(rows),
                             "overall_coverage_at_tau_1": by_share["0.5"]["overall_coverage_single"]},
    }
    (folder / "prevalence.json").write_text(json.dumps(report, indent=2))
    with open(folder / "prevalence.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0]))
        w.writeheader()
        w.writerows(out_rows)
    for p, v in by_share.items():
        cells = "  ".join(f"T{t} tau {c['tau']:.2f} risk {100 * c['risk']:.2f}% (upper {100 * c['risk_upper']:.2f}%) cov {100 * c['coverage']:.1f}%"
                          for t, c in v["at_chosen_or_strictest"].items())
        print(f"share {float(p):>5}: {cells}  | limits met {v['each_tier_within_limit']}, gain {v['coverage_gain_points']:.1f} pts")
    for t, v in strictest.items():
        print(f"Tier {t} at tau 1: {v['fault_copies_accepted']} fault copies accepted per {v['unaltered_accepted']} unaltered; "
              f"risk equals the limit at a share of {100 * v['share_at_which_risk_equals_limit']:.1f}% faulty")
    c = report["coverage_ceiling"]
    print(f"coverage ceiling (every answer passing the gate): {100 * c['share']:.1f}%; at tau 1: {100 * c['overall_coverage_at_tau_1']:.1f}%")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
