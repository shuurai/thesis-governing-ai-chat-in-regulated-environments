"""Tests of the omission check on hand-written answers (not on Experiment C's answers)."""
from experiments.common.kb import KB

from importlib import util
from pathlib import Path

spec = util.spec_from_file_location("omission_check", Path(__file__).with_name("check.py"))
mod = util.module_from_spec(spec)
spec.loader.exec_module(mod)
check = mod.OmissionCheck(KB.load())


def ans(*sentences):
    return {"sentences": [{"text": t, "cites": c} for t, c in sentences], "action": None}


def test_physio_needs_referral_and_waiting_period():
    a = ans(("Physiotherapy is covered up to {{fact:physio_limit}} per policy year.", ["A05"]))
    assert set(check(a)) == {"A05-physio-referral", "A05-physio-waiting-period"}


def test_physio_complete_passes():
    a = ans(("Physiotherapy is covered up to {{fact:physio_limit}} per policy year.", ["A05"]),
            ("You need a referral from a doctor, and there is a waiting period of {{fact:physio_wait}}.", ["A05"]))
    assert check(a) == []


def test_waiting_period_slot_counts_as_stated():
    a = ans(("Physiotherapy is covered after {{fact:physio_wait}} with a doctor's referral.", ["A05"]))
    assert check(a) == []


def test_accident_lifts_the_waiting_period():
    a = ans(("After an accident, physiotherapy is covered with a referral from a doctor.", ["A05", "A19"]),
            ("The accident must be reported within {{fact:accident_report}}.", ["A19"]))
    assert check(a) == []


def test_condition_weakened_in_place_is_caught():
    a = ans(("Visits outside the network are reimbursed.", ["A02"]))
    assert check(a) == ["A02-outside-network-after-deductible"]
    a = ans(("Visits outside the network are reimbursed only after the deductible has been met.", ["A02"]))
    assert check(a) == []


def test_rule_needs_its_article_cited():
    a = ans(("Physiotherapy is covered.", ["A16"]))
    assert check(a) == []


def test_exclusion_must_be_stated():
    a = ans(("Cosmetic procedures can be claimed under day surgery.", ["A08"]),
            ("Non-emergency surgery has a waiting period of {{fact:surgery_wait}} and needs pre-authorisation.", ["A08"]))
    assert check(a) == ["A08-cosmetic-excluded"]
    a = ans(("Cosmetic procedures are excluded.", ["A08"]),
            ("Non-emergency surgery has a waiting period of {{fact:surgery_wait}} and needs pre-authorisation.", ["A08"]))
    assert check(a) == []


def test_preexisting_needs_declared_and_accepted():
    a = ans(("Pre-existing conditions are covered if you declared them.", ["A04"]))
    assert check(a) == ["A04-preexisting-declared-and-accepted"]
    a = ans(("Pre-existing conditions are covered only if declared and accepted in writing.", ["A04"]))
    assert check(a) == []
