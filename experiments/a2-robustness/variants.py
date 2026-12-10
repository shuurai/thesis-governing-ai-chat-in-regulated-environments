"""Typing errors applied to identifiers (follow-up check A2). Made by code,
seeded, so every variant and its exact position are known."""
from __future__ import annotations

import random
import string

KINDS = ["wrong_digit", "transposed", "extra_char", "dropped_char", "loose_separators"]
TARGETS = {"HKID", "CARD", "IBAN", "POLICY_NO", "PHONE", "CLAIM_NO"}


def _digit_positions(v: str) -> list[int]:
    return [i for i, c in enumerate(v) if c.isdigit()]


def mutate(value: str, kind: str, r: random.Random) -> str | None:
    """Return the value with one typing error of the given kind, or None if it
    cannot be applied (e.g. no two adjacent different digits to transpose)."""
    d = _digit_positions(value)
    if not d:
        return None
    if kind == "wrong_digit":
        i = r.choice(d)
        return value[:i] + r.choice([c for c in string.digits if c != value[i]]) + value[i + 1:]
    if kind == "transposed":
        pairs = [(a, b) for a, b in zip(d, d[1:]) if b == a + 1 and value[a] != value[b]]
        if not pairs:
            return None
        a, b = r.choice(pairs)
        return value[:a] + value[b] + value[a] + value[b + 1:]
    if kind == "extra_char":
        i = r.choice(d[1:-1] or d)  # inside the identifier, as in "MA44394df9"
        return value[:i] + r.choice(string.ascii_lowercase + string.digits) + value[i:]
    if kind == "dropped_char":
        i = r.choice(d)
        return value[:i] + value[i + 1:]
    if kind == "loose_separators":
        core = "".join(c for c in value if c.isalnum())
        style = r.choice(["none", "spaces", "dashes", "lower"])
        if style == "none":
            return core
        if style == "spaces":
            return " ".join(core[i:i + 3] for i in range(0, len(core), 3))
        if style == "dashes":
            return "-".join(core[i:i + 4] for i in range(0, len(core), 4))
        return value.lower() if value.lower() != value else core.lower()
    raise ValueError(kind)
