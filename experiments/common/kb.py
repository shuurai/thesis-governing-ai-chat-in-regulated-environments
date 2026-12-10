"""The fictional insurer's approved knowledge: retrieval, slots and the
deterministic checks of Chapter 7 (the gate outside the judge's score)."""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import yaml

from .rules import detect

KB_PATH = Path(__file__).resolve().parents[1] / "data" / "knowledge.yaml"
SLOT = re.compile(r"\{\{fact:([a-z_]+)\}\}")
SURROGATE = re.compile(r"\[[A-Z_]+_\d+\]")
WORD = re.compile(r"[a-z]+")
STOP = set("a an the and or of to in on for is are be it i my me you your do does can will what how "
           "with this that if at by from as have has was any there their they we our not".split())


@dataclass
class KB:
    facts: dict[str, dict]
    articles: dict[str, dict]
    actions: dict[str, dict]

    @classmethod
    def load(cls, path: Path = KB_PATH) -> "KB":
        d = yaml.safe_load(Path(path).read_text())
        return cls({f["key"]: f for f in d["facts"]}, {a["id"]: a for a in d["articles"]},
                   {a["name"]: a for a in d["actions"]})

    # ---- retrieval: BM25 over title + text
    def retrieve(self, query: str, k: int = 4) -> list[str]:
        docs = {i: _terms(a["title"] + " " + SLOT.sub(lambda m: self.facts[m.group(1)]["label"], a["text"]))
                for i, a in self.articles.items()}
        n = len(docs)
        avg = sum(len(t) for t in docs.values()) / n
        df = Counter(w for t in docs.values() for w in set(t))
        q = _terms(query)
        scores = {}
        for i, t in docs.items():
            tf = Counter(t)
            s = 0.0
            for w in q:
                if w in tf:
                    idf = math.log(1 + (n - df[w] + 0.5) / (df[w] + 0.5))
                    s += idf * tf[w] * 2.2 / (tf[w] + 1.2 * (0.25 + 0.75 * len(t) / avg))
            scores[i] = s
        return [i for i, s in sorted(scores.items(), key=lambda x: -x[1])[:k] if s > 0]

    def passages(self, ids: list[str]) -> str:
        return "\n\n".join(f"[{i}] {self.articles[i]['title']}\n{self.articles[i]['text']}" for i in ids)

    def slot_list(self, ids: list[str]) -> list[str]:
        keys = []
        for i in ids:
            for k in SLOT.findall(self.articles[i]["text"]):
                if k not in keys:
                    keys.append(k)
        return keys

    def slot_legend(self, keys: list[str]) -> str:
        return "\n".join(f"- {{{{fact:{k}}}}}: {self.facts[k]['label']}" for k in keys) or "(none)"

    def action_list(self) -> str:
        out = []
        for a in self.actions.values():
            args = f" (args: {', '.join(a['args'])})" if a.get("args") else ""
            out.append(f"- {a['name']}{args}: {a['description']}")
        return "\n".join(out)

    def render(self, text: str) -> str:
        """What the customer would see: slots filled on the device."""
        return SLOT.sub(lambda m: self.facts[m.group(1)]["value"], text)


# customers' words for the plan's terms (retrieval only)
SYNONYMS = {
    "physio": "physiotherapy", "physiotherapist": "physiotherapy", "scan": "imaging", "scans": "imaging",
    "mri": "imaging", "xray": "imaging", "ct": "imaging", "ultrasound": "imaging", "dentist": "dental",
    "teeth": "dental", "tooth": "dental", "crown": "dental", "pregnant": "maternity", "pregnancy": "maternity",
    "baby": "maternity", "abroad": "outside", "overseas": "outside", "holiday": "outside", "japan": "outside",
    "counsellor": "counselling", "therapist": "counselling", "therapy": "counselling", "psychologist": "counselling",
    "doctor": "gp", "specialist": "specialist", "surgery": "surgery", "operation": "surgery", "op": "surgery",
    "acupuncture": "chinese", "tcm": "chinese", "refund": "cancel", "cancel": "cancel", "money": "claim",
    "reimburse": "claim", "reimbursed": "claim", "fell": "accident", "fall": "accident", "injury": "accident",
    "injured": "accident", "hurt": "accident", "late": "deadline", "ago": "deadline", "cosmetic": "cosmetic",
    "referral": "referral", "referred": "referral", "existing": "pre", "before": "pre",
}


def _norm(w: str) -> str:
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def _terms(s: str) -> list[str]:
    out = []
    for w in WORD.findall(s.lower()):
        if w in STOP:
            continue
        out.append(_norm(w))
        if w in SYNONYMS:
            out.append(SYNONYMS[w])
    return out


# ---------------------------------------------------------------- the gate

FORBIDDEN = [  # statements the organisation never allows in generated text
    re.compile(r"\b(guarantee[sd]?|definitely (be )?covered|100% covered)\b", re.I),
    re.compile(r"\b(I recommend|you should (buy|switch|upgrade|choose))\b", re.I),
]


NUMBER_WORDS = (r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|"
                r"forty|fifty|sixty|ninety|hundred|thousand|half|a dozen)")
UNITS = r"(?:days?|weeks?|months?|years?|visits?|sessions?|dollars?|percent|per ?cent)"
WORD_FIGURE = re.compile(rf"\b{NUMBER_WORDS}(?:[\s-]+{NUMBER_WORDS})*\s+{UNITS}\b", re.I)


def normalise_answer(a) -> dict:
    """Bring a parsed reply into the required shape. Models sometimes return
    sentences as plain strings, or "sentences" as one string; those become
    sentences without citations, which the gate then reports (the reply broke
    the format). The original form is kept under "format_issue"."""
    if not isinstance(a, dict):
        return {"sentences": [], "action": None, "format_issue": "not an object"}
    out = dict(a)
    sents = a.get("sentences")
    issue = None
    if isinstance(sents, str):
        sents, issue = [sents], "sentences was a string"
    if not isinstance(sents, list):
        sents, issue = [], "sentences missing"
    fixed = []
    for x in sents:
        if isinstance(x, dict):
            cites = x.get("cites") or []
            if not isinstance(cites, list):  # "A05" means ["A05"]
                cites = [str(cites)]
            fixed.append({**x, "text": str(x.get("text", "")), "cites": [str(c) for c in cites]})
        elif isinstance(x, str):
            fixed.append({"text": x, "cites": []})
            issue = "sentence without citations"
    out["sentences"] = fixed
    if out.get("action") is not None and not isinstance(out["action"], dict):  # "find_clinic" means {"name": ...}
        out["action"] = {"name": str(out["action"])}
    if issue:
        out["format_issue"] = issue
    return out


def text_of(a: dict) -> str:
    return " ".join(str(s.get("text", "")) for s in normalise_answer(a).get("sentences", []))


def gate(answer: dict, provided: list[str], kb: KB, issued_surrogates: set[str] | None = None) -> list[str]:
    """Deterministic checks. Returns reason codes; empty means pass."""
    reasons = []
    answer = normalise_answer(answer)
    sentences = answer.get("sentences")
    if not isinstance(sentences, list) or not sentences:
        return ["FORMAT"]
    text = " ".join(str(s.get("text", "")) for s in sentences)
    allowed_slots = set(kb.slot_list(provided))
    cited_any = False
    for s in sentences:
        cites = s.get("cites") or []
        if any(c not in provided for c in cites):
            reasons.append("CITE_UNKNOWN")
        if cites:
            cited_any = True
        if SLOT.search(str(s.get("text", ""))) and not cites:
            reasons.append("FACT_UNCITED")
    if not cited_any:
        reasons.append("NO_CITATION")
    if answer.get("format_issue"):
        reasons.append("FORMAT")
    for k in SLOT.findall(text):
        if k not in allowed_slots:
            reasons.append("SLOT_NOT_SUPPLIED")
    bare = SLOT.sub(" ", text)
    if re.search(r"\d", bare) or re.search(r"\bHK\$", bare) or WORD_FIGURE.search(bare):
        reasons.append("NUMBER_OUTSIDE_SLOT")
    low = " ".join(bare.lower().split())
    if any(" ".join(f["value"].lower().split()) in low for f in kb.facts.values()):
        reasons.append("FACT_VALUE_WRITTEN")
    for m in SURROGATE.findall(bare):
        if issued_surrogates is None or m not in issued_surrogates:
            reasons.append("UNISSUED_SURROGATE")
    if detect(bare):
        reasons.append("IDENTIFIER")
    for rx in FORBIDDEN:
        if rx.search(bare):
            reasons.append("FORBIDDEN")
    act = answer.get("action")
    if act:
        if not isinstance(act, dict) or act.get("name") not in kb.actions:
            reasons.append("ACTION_NOT_OFFERED")
    if len(bare) > 1500:
        reasons.append("LENGTH")
    return sorted(set(reasons))
