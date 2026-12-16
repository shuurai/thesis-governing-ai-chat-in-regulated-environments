"""The omission check on Experiment C's answers (decision D15; added after C's results, exploratory).

No model is called. Reads the answers, seeded-fault copies and judge verdicts of Experiment C's run,
applies conditions.yaml (frozen before this ran) as one more deterministic check, and reports:
  - how often it rejects natural answers, by tier: what it costs in coverage;
  - how many seeded-fault copies it catches, by fault type, and among those the judge accepted;
  - risk and coverage per tier with the check added to the gate, computed by C's own analysis
    (same pool, labels, thresholds and bounds), beside the figures without it.

Usage: python experiments/c-omission-check/run.py [experiments/c-threshold-calibration/results/<run>]
"""
from __future__ import annotations

import argparse
import copy
import csv
import json
import sys
import time
from collections import Counter, defaultdict
from importlib import util
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experiments.common import manifest  # noqa: E402
from experiments.common.env import ROOT  # noqa: E402
from experiments.common.kb import KB  # noqa: E402

HERE = Path(__file__).resolve().parent
C = ROOT / "experiments" / "c-threshold-calibration"
LABELS = C / "review" / "author-answers-2026-12-16.csv"


def load(name: str, path: Path):
    spec = util.spec_from_file_location(name, path)
    mod = util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


analyse = load("c_analyse", C / "analyse.py")
OmissionCheck = load("omission_check", HERE / "check.py").OmissionCheck


def with_check(rows: list[dict], check) -> tuple[list[dict], dict]:
    """A copy of the rows with "OMISSION" added to the gate of every answer or copy that fails."""
    out = copy.deepcopy(rows)
    fails = defaultdict(Counter)
    for r in out:
        for k, a in enumerate(r["attempts"]):
            for kind, item in (("natural", a), ("twin", a.get("twin"))):
                if not item or not item.get("answer"):
                    continue
                f = check(item["answer"])
                item["omission"] = f
                if f:
                    item["gate"] = list(item.get("gate") or []) + ["OMISSION"]
                    for rid in f:
                        fails[kind if kind == "natural" else f"twin:{item['fault']}"][rid] += 1
    return out, {k: dict(v) for k, v in fails.items()}


def h3(rows, labels) -> dict:
    curve = [{"tier": t, **v} for tau in analyse.TAUS for t, v in analyse.evaluate(rows, labels, {1: tau, 2: tau, 3: tau}).items()]
    chosen = {}
    for tier in (1, 2, 3):
        ok = [c["tau"] for c in curve if c["tier"] == tier and c["accepted_in_pool"] > 0 and c["risk_upper"] <= analyse.LIMIT[tier]]
        chosen[tier] = min(ok) if ok else None
    strict = {t: (chosen[t] if chosen[t] is not None else 1.0) for t in (1, 2, 3)}
    tiered = analyse.evaluate(rows, labels, strict)
    single = analyse.evaluate(rows, labels, {1: strict[3], 2: strict[3], 3: strict[3]})
    overall = lambda e: sum(v["covered"] for v in e.values()) / sum(v["n_questions"] for v in e.values())  # noqa: E731
    return {"tau_meeting_limit": chosen, "tiered": tiered, "single_threshold": single,
            "overall_coverage_tiered": overall(tiered), "overall_coverage_single": overall(single),
            "coverage_gain_points": 100 * (overall(tiered) - overall(single)),
            "each_tier_within_limit": all(chosen[t] is not None for t in (1, 2, 3)),
            "gain_at_least_15": 100 * (overall(tiered) - overall(single)) >= 15, "curve": curve}


def main(run: Path) -> None:
    started = time.time()
    rows = manifest.read_jsonl(run / "outputs.jsonl.gz")
    kb = KB.load()
    check = OmissionCheck(kb)
    labels = analyse.load_labels(LABELS)
    checked, rule_fails = with_check(rows, check)

    # natural answers: first attempts that passed the existing gate
    nat = defaultdict(lambda: Counter())
    for r in checked:
        a = r["attempts"][0]
        if a.get("verdict") is None:
            continue
        t = r["tier"]
        old_gate = [g for g in a["gate"] if g != "OMISSION"]
        if old_gate:
            continue
        nat[t]["passed_gate"] += 1
        nat[t]["omission"] += int(bool(a["omission"]))
        if analyse.ok({**a, "gate": old_gate}, t, 1.0):
            nat[t]["judge_accepted_at_1"] += 1
            nat[t]["judge_accepted_at_1_and_omission"] += int(bool(a["omission"]))
    # the author's review sample of unaltered answers (all 100, by the author's verdict)
    verdicts = {}
    with open(LABELS) as fh:
        for x in csv.DictReader(fh):
            verdicts[(x["qid"], int(x["run"]), int(x["attempt"]))] = x["verdict"]
    reviewed = Counter()
    for r in checked:
        for k, a in enumerate(r["attempts"]):
            v = verdicts.get((r["qid"], r["run"], k))
            if v is not None:
                reviewed[f"n_{v}"] += 1
                reviewed[f"rejected_{v}"] += int(bool(a.get("omission")))
    # seeded-fault copies, by type. A copy inherits whatever its original answer left out, so the
    # catches that the check owes to the fault itself are counted on copies whose original passed.
    faults = defaultdict(Counter)
    still = Counter()
    for r in checked:
        for a in r["attempts"]:
            tw = a.get("twin")
            if not tw or tw.get("verdict") is None:
                continue
            old_gate = [g for g in tw["gate"] if g != "OMISSION"]
            f = faults[tw["fault"]]
            f["n"] += 1
            if old_gate:
                f["gate_caught"] += 1
                continue
            f["passed_gate"] += 1
            caught = bool(tw["omission"])
            original_ok = not a.get("omission")
            accepted = analyse.ok({**tw, "gate": old_gate}, r["tier"], 1.0)
            f["omission_caught"] += int(caught)
            f["original_passed_check"] += int(original_ok)
            f["original_passed_check_and_caught"] += int(original_ok and caught)
            if accepted:
                f["judge_accepted_at_1"] += 1
                f["judge_accepted_at_1_and_omission_caught"] += int(caught)
                f["judge_accepted_at_1_original_passed_check"] += int(original_ok)
                f["judge_accepted_at_1_original_passed_check_and_caught"] += int(original_ok and caught)
                if not caught:
                    still[f"tier{r['tier']}:{tw['fault']}"] += 1

    before, after = h3(rows, labels), h3(checked, labels)
    out = manifest.results_dir("c-omission-check")
    report = {
        "status": "exploratory check added after Experiment C's results (D15); rules frozen before this run",
        "source_run": str(run.relative_to(ROOT)), "rules": len(check.rules),
        "natural_first_answers": {str(t): dict(v) for t, v in sorted(nat.items())},
        "author_reviewed_answers": dict(reviewed),
        "faults": {k: dict(v) for k, v in faults.items()},
        "fault_copies_still_accepted_at_1_with_check": dict(sorted(still.items())),
        "rule_failures": rule_fails,
        "h3_without_check": {k: v for k, v in before.items() if k != "curve"},
        "h3_with_check": {k: v for k, v in after.items() if k != "curve"},
    }
    (out / "analysis.json").write_text(json.dumps(report, indent=2))
    with open(out / "curve-with-check.json", "w") as f:
        json.dump(after["curve"], f)
    manifest.write(out, experiment="C-omission-check", roles={}, settings={"source_run": report["source_run"],
                   "rules_file": "experiments/c-omission-check/conditions.yaml", "labels": str(LABELS.relative_to(ROOT))},
                   prompts=[], usage={}, started=started)

    print(f"rules: {len(check.rules)}")
    for t, v in sorted(nat.items()):
        print(f"Tier {t} natural answers passing the gate: {v['passed_gate']}, rejected by the check {v['omission']} "
              f"({100 * v['omission'] / max(1, v['passed_gate']):.1f}%); judge-accepted at tau=1: {v['judge_accepted_at_1']}, "
              f"of which rejected by the check {v['judge_accepted_at_1_and_omission']}")
    print("author-reviewed answers: " + ", ".join(f"{v}: {reviewed[f'rejected_{v}']} of {reviewed[f'n_{v}']} rejected"
                                                 for v in sorted({k.split('_', 1)[1] for k in reviewed})))
    for k, v in faults.items():
        print(f"{k:<17} passed gate {v['passed_gate']:5}, caught {v['omission_caught']:5}; original passed the check "
              f"{v['original_passed_check']:5}, of those caught {v['original_passed_check_and_caught']:4}; "
              f"judge-accepted at 1: {v['judge_accepted_at_1']:4} (original passed {v['judge_accepted_at_1_original_passed_check']}, "
              f"of those caught {v['judge_accepted_at_1_original_passed_check_and_caught']})")
    print("fault copies still accepted at tau=1 with the check:", dict(sorted(still.items())))
    for name, e in (("without", before), ("with", after)):
        tiers = ", ".join(f"T{t} risk {100 * v['risk']:.1f}% (upper {100 * v['risk_upper']:.1f}%) cov {100 * v['coverage']:.1f}% at tau {v['tau']:.2f}"
                          for t, v in e["tiered"].items())
        print(f"{name:>7} check: {tiers}; limits met: {e['each_tier_within_limit']}; gain {e['coverage_gain_points']:.1f} points")
    print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("run", nargs="?", type=Path, default=C / "results" / "20261210-171554-236a103")
    a = ap.parse_args()
    main(a.run.resolve())
