"""A deterministic check for omitted conditions (decision D15, added after Experiment C's results).

An answer fails a rule of conditions.yaml when it cites the rule's article, a sentence citing that
article makes the claim the condition qualifies, and the answer nowhere states the condition.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experiments.common.kb import KB, SLOT, normalise_answer  # noqa: E402

RULES = Path(__file__).resolve().parent / "conditions.yaml"


class OmissionCheck:
    def __init__(self, kb: KB, path: Path = RULES):
        d = yaml.safe_load(path.read_text())
        self.kb = kb
        self.rules = [{**r, "claim_rx": re.compile(r["claim"], re.I),
                       "requires_rx": [re.compile(p, re.I) for p in r["requires"]],
                       "unless_rx": re.compile(r["unless"], re.I) if r.get("unless") else None}
                      for r in d["rules"]]
        unknown = {r["article"] for r in self.rules} - set(kb.articles)
        if unknown:
            raise ValueError(f"conditions.yaml names unknown articles: {sorted(unknown)}")

    def _read(self, text: str) -> str:
        """Slots read as their labels, so a slot for a condition counts as stating it."""
        return SLOT.sub(lambda m: f"[{self.kb.facts[m.group(1)]['label']}]" if m.group(1) in self.kb.facts else " ", text)

    def __call__(self, answer) -> list[str]:
        a = normalise_answer(answer)
        sents = [(self._read(s["text"]), set(s["cites"])) for s in a["sentences"]]
        full = " ".join(t for t, _ in sents)
        cited = set().union(*(c for _, c in sents)) if sents else set()
        failed = []
        for r in self.rules:
            if r["article"] not in cited:
                continue
            scope = " ".join(t for t, c in sents if r["article"] in c)
            if not r["claim_rx"].search(scope):
                continue
            if r["unless_rx"] and r["unless_rx"].search(full):
                continue
            if all(rx.search(full) for rx in r["requires_rx"]):
                continue
            failed.append(r["id"])
        return failed
