"""Fake identifiers with valid check digits, and their validators.

Every value is invented. Validators are shared with the rule layer (rules.py),
so a generated identifier always round-trips through its own check.
"""
from __future__ import annotations

import random
import string
from datetime import date, timedelta

# ---------------------------------------------------------------- validators


def luhn_ok(digits: str) -> bool:
    d = [int(c) for c in digits if c.isdigit()]
    if len(d) < 12:
        return False
    total = 0
    for i, n in enumerate(reversed(d)):
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def iban_ok(iban: str) -> bool:
    s = "".join(iban.split()).upper()
    if len(s) < 15 or not s[:2].isalpha() or not s[2:4].isdigit():
        return False
    s = s[4:] + s[:4]
    num = "".join(str(int(c, 36)) for c in s)
    return int(num) % 97 == 1


def _hkid_value(c: str) -> int:
    return 36 if c == " " else (int(c) if c.isdigit() else ord(c) - 55)


def hkid_check(prefix: str, digits: str) -> str:
    """Check character for a Hong Kong identity card number."""
    p = prefix.upper()
    if len(p) == 1:
        p = " " + p
    chars = p + digits
    total = sum(_hkid_value(c) * w for c, w in zip(chars, range(9, 1, -1)))
    r = (11 - total % 11) % 11
    return "A" if r == 10 else str(r)


def hkid_ok(text: str) -> bool:
    s = "".join(c for c in text.upper() if c.isalnum())
    if len(s) not in (8, 9):
        return False
    prefix = s[:-7]
    digits, check = s[-7:-1], s[-1]
    if not prefix.isalpha() or not digits.isdigit():
        return False
    return hkid_check(prefix, digits) == check


def policy_check(body: str) -> str:
    """Mod-11 check digit for the fictional insurer's policy numbers (NW + 8 digits + check)."""
    total = sum(int(c) * w for c, w in zip(body, range(9, 1, -1)))
    r = (11 - total % 11) % 11
    return "X" if r == 10 else str(r)


def policy_ok(text: str) -> bool:
    s = "".join(c for c in text.upper() if c.isalnum())
    if not (s.startswith("NW") and len(s) == 11 and s[2:10].isdigit()):
        return False
    return policy_check(s[2:10]) == s[10]


# ---------------------------------------------------------------- generators


class IdFactory:
    """Seeded generator of fictional people and identifiers."""

    FIRST = ["Amelia", "Ben", "Chloe", "Daniel", "Emily", "Felix", "Grace", "Henry", "Isla",
             "Jack", "Katie", "Liam", "Mia", "Noah", "Olivia", "Peter", "Ruby", "Samuel",
             "Tara", "Victor", "Wendy", "Ka Ming", "Wai Yee", "Siu Fung", "Mei Ling",
             "Chun Kit", "Hoi Yan", "Ho Yin", "Suk Man", "Tsz Ching", "Wing Hei"]
    LAST = ["Chan", "Wong", "Lee", "Cheung", "Lau", "Ng", "Ho", "Leung", "Lam", "Tang",
            "Smith", "Taylor", "Brown", "Wilson", "Harris", "Clarke", "Patel", "Murray",
            "Fung", "Yip", "Kwok", "Mak", "Tsang", "Lo"]
    STREETS = ["Harbour View Road", "Garden Terrace", "Lotus Street", "Pine Crescent",
               "Victoria Lane", "Sunrise Avenue", "Kingfisher Road", "Maple Path",
               "Orchid Drive", "Lighthouse Street", "Hillside Road", "Bamboo Grove"]
    ESTATES = ["Seaview Court", "Parkside Mansion", "Golden Heights", "Riverside Gardens",
               "Jade Tower", "Cloud Terrace", "Pearl Court"]
    DISTRICTS = ["Tai Koo", "Sha Tin", "Mong Kok", "Kennedy Town", "Tsuen Wan",
                 "Sai Kung", "Tseung Kwan O", "Happy Valley", "Tuen Mun", "Discovery Bay"]
    BANKS = ["HMBK", "FICT", "DEMO", "TEST"]
    CONDITIONS = ["a torn knee ligament", "lower back pain", "a frozen shoulder",
                  "tennis elbow", "a sprained ankle", "migraines", "type 2 diabetes",
                  "high blood pressure", "asthma", "a herniated disc", "plantar fasciitis",
                  "a hip replacement last year", "anxiety", "eczema", "a wrist fracture"]
    TREATMENTS = ["physiotherapy", "an MRI scan", "knee arthroscopy", "acupuncture",
                  "chiropractic sessions", "a cataract operation", "a dental crown",
                  "counselling sessions", "an endoscopy", "a specialist consultation"]
    RELATIONS = ["wife", "husband", "son", "daughter", "mother", "father", "partner"]
    EMAIL_DOMAINS = ["example.com", "example.org", "example.net"]

    def __init__(self, seed: int):
        self.r = random.Random(seed)

    def person_name(self) -> str:
        return f"{self.r.choice(self.FIRST)} {self.r.choice(self.LAST)}"

    def address(self) -> str:
        r = self.r
        if r.random() < 0.5:
            return (f"Flat {r.randint(1, 40)}{r.choice('ABCDEFGH')}, {r.choice(self.ESTATES)}, "
                    f"{r.randint(1, 220)} {r.choice(self.STREETS)}, {r.choice(self.DISTRICTS)}")
        return f"{r.randint(1, 220)} {r.choice(self.STREETS)}, {r.choice(self.DISTRICTS)}"

    def phone(self) -> str:
        r = self.r
        n = f"{r.choice('569')}{r.randint(0, 9999999):07d}"
        style = r.random()
        if style < 0.4:
            return f"{n[:4]} {n[4:]}"
        if style < 0.7:
            return f"+852 {n[:4]} {n[4:]}"
        return n

    def email(self, name: str) -> str:
        first, *rest = name.lower().split()
        last = rest[-1] if rest else "x"
        sep = self.r.choice([".", "_", ""])
        return f"{first}{sep}{last}{self.r.randint(1, 99)}@{self.r.choice(self.EMAIL_DOMAINS)}"

    def hkid(self) -> str:
        r = self.r
        prefix = r.choice(string.ascii_uppercase) if r.random() < 0.9 else \
            "".join(r.choice(string.ascii_uppercase) for _ in range(2))
        digits = f"{r.randint(0, 999999):06d}"
        return f"{prefix}{digits}({hkid_check(prefix, digits)})"

    def card(self) -> str:
        r = self.r
        body = "4" + "".join(str(r.randint(0, 9)) for _ in range(14))
        for c in "0123456789":
            if luhn_ok(body + c):
                n = body + c
                break
        style = r.random()
        if style < 0.6:
            return " ".join(n[i:i + 4] for i in range(0, 16, 4))
        if style < 0.8:
            return "-".join(n[i:i + 4] for i in range(0, 16, 4))
        return n

    def iban(self) -> str:
        r = self.r
        bban = r.choice(self.BANKS) + f"{r.randint(0, 999999):06d}" + f"{r.randint(0, 99999999):08d}"
        for chk in range(100):
            cand = f"GB{chk:02d}{bban}"
            if iban_ok(cand):
                break
        if r.random() < 0.6:
            return " ".join(cand[i:i + 4] for i in range(0, len(cand), 4))
        return cand

    def policy_no(self) -> str:
        body = f"{self.r.randint(0, 99999999):08d}"
        n = f"NW{body}{policy_check(body)}"
        return n if self.r.random() < 0.6 else f"NW-{body}-{n[-1]}"

    def claim_no(self) -> str:
        return f"CL-{self.r.randint(0, 9999999):07d}"

    def dob(self) -> str:
        d = date(1950, 1, 1) + timedelta(days=self.r.randint(0, 365 * 55))
        style = self.r.random()
        if style < 0.4:
            return d.strftime("%d/%m/%Y")
        if style < 0.7:
            return d.strftime("%-d %B %Y")
        return d.strftime("%Y-%m-%d")

    def condition(self) -> str:
        return self.r.choice(self.CONDITIONS)

    def treatment(self) -> str:
        return self.r.choice(self.TREATMENTS)

    def relation(self) -> str:
        return self.r.choice(self.RELATIONS)

    def profile(self, idx: int) -> dict:
        """One fictional customer, with every value recorded."""
        name = self.person_name()
        return {
            "customer_id": f"C{idx:04d}",
            "NAME": name,
            "OTHER_NAME": self.person_name(),
            "RELATION": self.relation(),
            "ADDRESS": self.address(),
            "PHONE": self.phone(),
            "EMAIL": self.email(name),
            "HKID": self.hkid(),
            "CARD": self.card(),
            "IBAN": self.iban(),
            "POLICY_NO": self.policy_no(),
            "CLAIM_NO": self.claim_no(),
            "DOB": self.dob(),
            "CONDITION": self.condition(),
            "TREATMENT": self.treatment(),
        }


STRUCTURED = ["PHONE", "EMAIL", "HKID", "CARD", "IBAN", "POLICY_NO", "CLAIM_NO", "DOB"]
UNSTRUCTURED = ["NAME", "OTHER_NAME", "ADDRESS", "CONDITION", "TREATMENT"]
# Entity groups used in the H2 criteria (Chapter 3): names, addresses, free-text health details
H2_GROUP = {"NAME": "name", "OTHER_NAME": "name", "ADDRESS": "address",
            "CONDITION": "health", "TREATMENT": "health"}
