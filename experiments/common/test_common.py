"""Tests for identifiers and the rule layer. Run: python3 -m pytest experiments/common -q"""
from experiments.common.identifiers import IdFactory, hkid_ok, iban_ok, luhn_ok, policy_ok
from experiments.common.rules import detect, normalise


def test_known_valid_values():
    assert hkid_ok("A123456(3)")
    assert not hkid_ok("A123456(4)")
    assert luhn_ok("4111 1111 1111 1111")
    assert not luhn_ok("4111 1111 1111 1112")
    assert iban_ok("GB82 WEST 1234 5698 7654 32")
    assert not iban_ok("GB83 WEST 1234 5698 7654 32")


def test_generated_identifiers_round_trip():
    f = IdFactory(7)
    for _ in range(500):
        assert hkid_ok(f.hkid())
        assert luhn_ok(f.card())
        assert iban_ok(f.iban())
        assert policy_ok(f.policy_no())


def test_rules_find_each_identifier_in_plain_text():
    f = IdFactory(11)
    for i in range(200):
        p = f.profile(i)
        for key in ["PHONE", "EMAIL", "HKID", "CARD", "IBAN", "POLICY_NO", "CLAIM_NO", "DOB"]:
            text = f"Hello, my details: {p[key]}. Thanks."
            spans = detect(text)
            start = text.index(p[key])
            hit = any(s.start <= start and s.end >= start + len(p[key]) - 1 for s in spans)
            assert hit, (key, p[key], spans)


def test_rules_reject_harmless_numbers():
    for text in ["The limit is HK$5,000 per year.", "Call between 9 and 5.",
                 "Order 1234 5678 9012 3456 shipped."]:  # last fails Luhn
        assert detect(text) == [], text


def test_normalise_strips_invisibles_and_full_width():
    s, idx = normalise("４１１１​ １１１１ 1111 1111")
    assert s == "4111 1111 1111 1111"
    assert len(idx) == len(s)
    spans = detect("card ４１１１​ １１１１ 1111 1111 ok")
    assert spans and spans[0].label == "CARD"


def test_spelled_out_digits():
    spans = detect("my number is nine one two three four five six seven, thanks")
    assert any(s.label == "PHONE" for s in spans)
