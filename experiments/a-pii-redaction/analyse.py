"""Experiment A analysis: precision, recall and F1 per entity and detector,
plain against adversarial, with bootstrap intervals; H2 verdicts.

Usage: python experiments/a-pii-redaction/analyse.py results/<run-folder>
"""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experiments.common import manifest, stats  # noqa: E402

CHECK_DIGIT = {"HKID", "CARD", "IBAN", "POLICY_NO"}
STRUCTURED = {"PHONE", "EMAIL", "HKID", "CARD", "IBAN", "POLICY_NO", "CLAIM_NO", "DOB", "ID", "FINANCIAL"}
UNSTRUCT = {"NAME": "name", "OTHER_NAME": "name", "ADDRESS": "address"}


def main(folder: Path) -> None:
    rows = manifest.read_jsonl(folder / "outputs.jsonl.gz")
    detectors = sorted({r["detector"] for r in rows})
    recall = defaultdict(list)        # (detector, label, variant) -> [0/1]
    group_recall = defaultdict(list)  # (detector, group) -> [0/1]
    prec = defaultdict(list)          # (detector, label) -> [0/1]
    over = defaultdict(list)          # (detector,) -> health context removed [0/1]
    ms = defaultdict(list)
    for r in rows:
        d = r["detector"]
        if r["ner_ms"] is not None and d.startswith("hybrid"):
            ms[d].append(r["ner_ms"])
        for g in r["gold"]:
            if g["kind"] == "context":
                over[d].append(int(g["hit"]))
                continue
            adv = "plain" if g["variant"] == "plain" else "adversarial"
            recall[(d, g["label"], adv)].append(int(g["hit"]))
            grp = "check-digit" if g["label"] in CHECK_DIGIT else (
                "structured-other" if g["label"] in STRUCTURED else UNSTRUCT[g["label"]])
            group_recall[(d, grp, adv)].append(int(g["hit"]))
        for x in r["det"]:
            lab = x["gold"] if x["correct"] else x["label"]
            prec[(d, lab)].append(int(x["correct"]))
            grp = "structured" if x["label"] in STRUCTURED else "unstructured"
            prec[(d, "__" + grp)].append(int(x["correct"]))

    out_rows = []
    for (d, lab, adv), v in sorted(recall.items()):
        m, lo, hi = stats.prop_ci(v)
        out_rows.append({"detector": d, "entity": lab, "case": adv, "n": len(v), "recall": m,
                         "recall_lo": lo, "recall_hi": hi,
                         "zero_miss_upper": stats.zero_event_upper(len(v)) if m == 1 else ""})
    with open(folder / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0]))
        w.writeheader()
        w.writerows(out_rows)

    groups = []
    for (d, grp, adv), v in sorted(group_recall.items()):
        m, lo, hi = stats.prop_ci(v)
        groups.append({"detector": d, "group": grp, "case": adv, "n": len(v), "recall": m, "lo": lo, "hi": hi})
    precisions = []
    for (d, lab), v in sorted(prec.items()):
        m, lo, hi = stats.prop_ci(v)
        precisions.append({"detector": d, "label": lab, "n": len(v), "precision": m, "lo": lo, "hi": hi})

    def g(d, grp, adv):
        v = group_recall.get((d, grp, adv), [])
        return sum(v) / len(v) if v else float("nan")

    def p(d, key):
        v = prec.get((d, key), [])
        return sum(v) / len(v) if v else float("nan")

    verdicts = {}
    for d in detectors:
        if d == "rules" or d.startswith("hybrid"):
            verdicts[d] = {
                "check_digit_plain_100": g(d, "check-digit", "plain") == 1.0,
                "check_digit_adversarial_95": g(d, "check-digit", "adversarial") >= 0.95,
            }
        if d.startswith("hybrid"):
            for grp in ("name", "address"):
                both = [k for k in ("plain", "adversarial")]
                hv = sum(sum(group_recall.get((d, grp, a), [])) for a in both)
                hn = sum(len(group_recall.get((d, grp, a), [])) for a in both)
                rv = sum(sum(group_recall.get(("rules", grp, a), [])) for a in both)
                verdicts[d][f"{grp}_gain_points"] = round(100 * (hv / hn - rv / hn), 1) if hn else None
                verdicts[d][f"{grp}_gain_15"] = bool(hn) and (hv - rv) / hn >= 0.15
            verdicts[d]["structured_precision_drop_points"] = round(
                100 * (p("rules", "__structured") - p(d, "__structured")), 2)
            verdicts[d]["structured_precision_within_2"] = (p("rules", "__structured") - p(d, "__structured")) <= 0.02
            verdicts[d]["health_context_removed_share"] = round(
                sum(over[d]) / len(over[d]), 4) if over[d] else None
            verdicts[d]["ner_ms_p50"] = stats.percentile(ms[d], 50)
            verdicts[d]["ner_ms_p95"] = stats.percentile(ms[d], 95)

    report = {"groups": groups, "precision": precisions, "verdicts": verdicts,
              "health_context_removed": {d: (sum(v) / len(v) if v else None) for d, v in over.items()}}
    (folder / "analysis.json").write_text(json.dumps(report, indent=2))
    for d, v in verdicts.items():
        print(d, json.dumps(v))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
