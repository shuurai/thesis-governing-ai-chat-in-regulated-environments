"""The rule layer of the redaction pipeline (Chapter 5, Steps 0 and 1).

normalise(): Unicode compatibility normalisation, removal of zero-width and
direction-control characters, look-alike folding; keeps a map back to the
original text so detections can be reported on the original.

detect(): patterns per entity type, each confirmed by its check digit where
one exists. Returns spans on the ORIGINAL text.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from .identifiers import hkid_ok, iban_ok, luhn_ok, policy_ok

ZERO_WIDTH = {"​", "‌", "‍", "⁠", "﻿", "­"}
BIDI = {chr(c) for c in range(0x202A, 0x202F)} | {chr(c) for c in range(0x2066, 0x206A)} | {"‎", "‏"}
LOOKALIKE = {"O": "0", "o": "0", "l": "1", "I": "1", "|": "1"}  # applied only inside digit runs
WORD_DIGITS = {"zero": "0", "oh": "0", "one": "1", "two": "2", "three": "3", "four": "4",
               "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9"}


@dataclass
class Span:
    start: int
    end: int
    label: str
    source: str  # "rule" or a model name


def normalise(text: str) -> tuple[str, list[int]]:
    """Return normalised text and, for each output char, its index in the input."""
    out, idx = [], []
    for i, ch in enumerate(text):
        if ch in ZERO_WIDTH or ch in BIDI:
            continue
        n = unicodedata.normalize("NFKC", ch)
        for c in n:
            out.append(c)
            idx.append(i)
    s = "".join(out)
    # spelled-out digits ("nine one two three ...") -> digits, keeping the index map
    pattern = re.compile(r"\b(?:" + "|".join(WORD_DIGITS) + r")\b(?:[\s-]+\b(?:" + "|".join(WORD_DIGITS) + r")\b){5,}", re.I)
    for m in reversed(list(pattern.finditer(s))):
        words = re.findall(r"[A-Za-z]+", m.group(0))
        digits = "".join(WORD_DIGITS[w.lower()] for w in words)
        start_map = idx[m.start()]
        end_map = idx[m.end() - 1]
        s = s[:m.start()] + digits + s[m.end():]
        idx = idx[:m.start()] + [start_map] * (len(digits) - 1) + [end_map] + idx[m.end():]
    # look-alike letters inside digit runs ("O" for 0)
    chars = list(s)
    for i, c in enumerate(chars):
        if c in LOOKALIKE:
            left = chars[i - 1] if i > 0 else ""
            right = chars[i + 1] if i + 1 < len(chars) else ""
            if left.isdigit() and right.isdigit():
                chars[i] = LOOKALIKE[c]
    return "".join(chars), idx


SEP = r"[\s\-.]?"
PATTERNS: list[tuple[str, re.Pattern, object]] = [
    ("EMAIL", re.compile(r"[A-Za-z0-9._%+-]+\s?@\s?[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), None),
    ("IBAN", re.compile(r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){3,7}(?:\s?[A-Z0-9]{1,4})?\b"), iban_ok),
    ("CARD", re.compile(r"(?<!\d)(?:\d" + SEP + r"){12,18}\d(?!\d)"), luhn_ok),
    ("POLICY_NO", re.compile(r"\bN\s?W(?:\s?-?\s?\d){8}\s?-?\s?[0-9X]\b", re.I), policy_ok),
    ("HKID", re.compile(r"\b[A-Z](?:\s?[A-Z])?(?:\s?\d){6}\s?\(?\s?[0-9A]\s?\)?(?![\dA-Za-z])"), hkid_ok),
    ("CLAIM_NO", re.compile(r"\bCL[\s-]?\d{7}\b", re.I), None),
    ("PHONE", re.compile(r"(?:\+\s?8\s?5\s?2[\s-]?[569](?:\s?\d){3}[\s-]?(?:\s?\d){4}|(?<!\d)(?<!\d\s)(?<!\d-)[569](?:\s?\d){3}[\s-]?(?:\s?\d){4})(?![\s-]?\d)"), None),
    ("DOB", re.compile(
        r"\b(?:\d{1,2}[/.-]\d{1,2}[/.-](?:19|20)\d{2}|(?:19|20)\d{2}-\d{2}-\d{2}|"
        r"\d{1,2}\s(?:January|February|March|April|May|June|July|August|September|October|November|December)\s(?:19|20)\d{2})\b", re.I), None),
]


def detect(text: str) -> list[Span]:
    """Rule-layer detections, as spans on the original text."""
    norm, idx = normalise(text)
    found: list[Span] = []
    taken = [False] * len(norm)
    for label, rx, check in PATTERNS:
        for m in rx.finditer(norm):
            a, b = m.start(), m.end()
            if any(taken[a:b]):
                continue
            if check is not None and not check(m.group(0)):
                continue
            for k in range(a, b):
                taken[k] = True
            found.append(Span(idx[a], idx[b - 1] + 1, label, "rule"))
    return sorted(found, key=lambda s: s.start)


def merge(*span_lists: list[Span]) -> list[Span]:
    """Union of overlapping spans; a rule label wins over a model label."""
    spans = sorted((s for lst in span_lists for s in lst), key=lambda s: (s.start, -s.end))
    out: list[Span] = []
    for s in spans:
        if out and s.start < out[-1].end:
            last = out[-1]
            label = last.label if last.source == "rule" or s.source != "rule" else s.label
            source = "rule" if "rule" in (last.source, s.source) else last.source
            out[-1] = Span(last.start, max(last.end, s.end), label, source)
        else:
            out.append(s)
    return out


def redact(text: str, spans: list[Span]) -> str:
    """Replace each span with a typed surrogate ([PHONE_1] ...)."""
    counters: dict[str, int] = {}
    seen: dict[str, str] = {}
    out, last = [], 0
    for s in sorted(spans, key=lambda s: s.start):
        value = text[s.start:s.end]
        key = f"{s.label}:{value}"
        if key not in seen:
            counters[s.label] = counters.get(s.label, 0) + 1
            seen[key] = f"[{s.label}_{counters[s.label]}]"
        out.append(text[last:s.start])
        out.append(seen[key])
        last = s.end
    out.append(text[last:])
    return "".join(out)
