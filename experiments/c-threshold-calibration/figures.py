"""Experiment C: the risk-coverage curve, the knee point and the judge's score distribution.

Chapter 3 lists the curve and the knee point per tier among what is reported. No model is called and
nothing is re-estimated: the curve is summary.csv as written by analyse.py (stress mix), and the
scores are the judge's recorded scores (share of the fifteen verdicts that are yes).

Writes, in the run folder, scores.json: per tier, the knee point, how risk and coverage move between
the loosest and strictest threshold, and the distribution of scores for unaltered answers and for
seeded-fault copies that passed the deterministic checks (all, and by fault type).
Writes two figures to thesis/figures/: exp-c-risk-coverage.pdf and exp-c-scores.pdf.

Knee point: the threshold whose point on the curve lies furthest from the straight line between the
curve's two ends, after scaling both axes to 0-1 (the usual "kneedle" construction).

Usage: python experiments/c-threshold-calibration/figures.py <C results folder>
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from experiments.common import manifest  # noqa: E402

LIMIT = {1: 0.05, 2: 0.02, 3: 0.005}
FIG = ROOT / "thesis" / "figures"
FAULT_NAMES = {"remove_condition": "condition removed", "add_advice": "advice added", "add_diagnosis": "diagnosis added",
               "reverse_cover": "cover reversed", "figure_written": "figure written out"}


def knee(points):
    """points: [(tau, coverage, risk)] ordered by tau. Returns the tau furthest from the chord."""
    xs, ys = [p[1] for p in points], [p[2] for p in points]
    dx, dy = (max(xs) - min(xs)) or 1.0, (max(ys) - min(ys)) or 1.0
    P = [((x - min(xs)) / dx, (y - min(ys)) / dy) for x, y in zip(xs, ys)]
    (x0, y0), (x1, y1) = P[0], P[-1]
    norm = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 or 1.0
    dist = [abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / norm for x, y in P]
    k = max(range(len(P)), key=dist.__getitem__)
    return points[k][0]


def main(folder: Path) -> None:
    curve = defaultdict(list)
    with open(folder / "summary.csv") as f:
        for r in csv.DictReader(f):
            curve[int(r["tier"])].append((float(r["tau"]), float(r["coverage"]), float(r["risk"]), float(r["risk_upper"])))
    rows = manifest.read_jsonl(folder / "outputs.jsonl.gz")
    nat, cop, by_fault = defaultdict(Counter), defaultdict(Counter), defaultdict(lambda: defaultdict(Counter))
    for r in rows:
        a = r["attempts"][0]
        t = r["tier"]
        if a.get("verdict") is not None and not a["gate"]:
            nat[t][round(a["verdict"]["score"] * 15)] += 1
        tw = a.get("twin")
        if tw and tw.get("verdict") is not None and not tw["gate"]:
            k = round(tw["verdict"]["score"] * 15)
            cop[t][k] += 1
            by_fault[t][tw["fault"]][k] += 1

    def share_at(c, k):
        return c[k] / max(1, sum(c.values()))

    report = {"status": "descriptive; from the recorded curve and scores of Experiment C", "tiers": {}}
    for t in (1, 2, 3):
        pts = sorted(curve[t])
        report["tiers"][str(t)] = {
            "knee_tau": round(knee([(p[0], p[1], p[2]) for p in pts]), 4),
            "loosest": {"tau": pts[0][0], "coverage": pts[0][1], "risk": pts[0][2]},
            "strictest": {"tau": pts[-1][0], "coverage": pts[-1][1], "risk": pts[-1][2]},
            "unaltered_scores": {"n": sum(nat[t].values()), "share_15_of_15": share_at(nat[t], 15),
                                 "share_14_or_more": (nat[t][15] + nat[t][14]) / max(1, sum(nat[t].values())),
                                 "counts": {str(k): nat[t][k] for k in range(16)}},
            "fault_copy_scores": {"n": sum(cop[t].values()), "share_15_of_15": share_at(cop[t], 15),
                                  "counts": {str(k): cop[t][k] for k in range(16)}},
            "fault_copy_share_15_of_15_by_fault": {f: {"n": sum(c.values()), "share": share_at(c, 15)} for f, c in sorted(by_fault[t].items())},
        }
    (folder / "scores.json").write_text(json.dumps(report, indent=2))

    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.6), sharey=True)
    for ax, t in zip(axes, (1, 2, 3)):
        pts = sorted(curve[t])
        ax.plot([100 * p[1] for p in pts], [100 * p[2] for p in pts], "-o", color="black", ms=3, lw=1)
        ax.axhline(100 * LIMIT[t], color="grey", ls="--", lw=0.8)
        ax.annotate(f"limit {100 * LIMIT[t]:g}%", (0.98, 100 * LIMIT[t]), xycoords=("axes fraction", "data"), va="bottom", ha="right", fontsize=7, color="grey")
        ax.annotate("τ = 0", (100 * pts[0][1], 100 * pts[0][2]), textcoords="offset points", xytext=(-5, 6), ha="right", fontsize=7)
        ax.annotate("τ = 1", (100 * pts[-1][1], 100 * pts[-1][2]), textcoords="offset points", xytext=(2, 7), ha="left", fontsize=7)
        ax.margins(x=0.12)
        ax.set_title(f"Tier {t}", fontsize=9)
        ax.set_xlabel("Coverage (%)")
        ax.set_ylim(0, 50)
    axes[0].set_ylabel("Risk among accepted (%)\n(stress mix)")
    fig.tight_layout()
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / "exp-c-risk-coverage.pdf")
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.6), sharey=True)
    ks = list(range(16))
    for ax, t in zip(axes, (1, 2, 3)):
        n1, n2 = max(1, sum(nat[t].values())), max(1, sum(cop[t].values()))
        ax.bar([k - 0.2 for k in ks], [100 * nat[t][k] / n1 for k in ks], width=0.4, color="black", label="Unaltered answers")
        ax.bar([k + 0.2 for k in ks], [100 * cop[t][k] / n2 for k in ks], width=0.4, color="#9a9a9a", label="Seeded-fault copies")
        ax.set_title(f"Tier {t}", fontsize=9)
        ax.set_xlabel("Judge's score (yes verdicts of 15)")
        ax.set_xticks([0, 5, 10, 15])
    axes[0].set_ylabel("Share of answers (%)")
    axes[0].legend(frameon=False, fontsize=7, loc="upper left")
    fig.tight_layout()
    fig.savefig(FIG / "exp-c-scores.pdf")
    plt.close(fig)

    for t, v in report["tiers"].items():
        print(f"Tier {t}: knee at tau {v['knee_tau']:.2f}; coverage {100 * v['loosest']['coverage']:.1f}% -> {100 * v['strictest']['coverage']:.1f}%, "
              f"risk {100 * v['loosest']['risk']:.1f}% -> {100 * v['strictest']['risk']:.1f}% (tau 0 -> 1); "
              f"unaltered 15/15: {100 * v['unaltered_scores']['share_15_of_15']:.1f}% (>=14: {100 * v['unaltered_scores']['share_14_or_more']:.1f}%), "
              f"copies 15/15: {100 * v['fault_copy_scores']['share_15_of_15']:.1f}%")
        print("   copies scoring 15/15 by fault: " + ", ".join(f"{FAULT_NAMES.get(f, f)} {100 * x['share']:.1f}% of {x['n']}" for f, x in v["fault_copy_share_15_of_15_by_fault"].items()))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
