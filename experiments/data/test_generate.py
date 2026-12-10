import random
from experiments.common.identifiers import IdFactory
from experiments.common.rules import detect
from experiments.data.generate import fill, split_across_turns, check, VARIANTS, VARIANT_OK

TEMPLATE = ["Hi, I'm {{NAME}}, policy {{POLICY_NO}}. Call me on {{PHONE}}.",
            "My HKID is {{HKID}} and card {{CARD}}, email {{EMAIL}}."]

def covered(turns, s):
    spans = detect(turns[s["turn"]])
    return any(d.start <= s["start"] and d.end >= s["end"] for d in spans)

def test_fill_spans_are_exact():
    f = IdFactory(3)
    for i in range(100):
        p = f.profile(i); r = random.Random(i)
        turns, spans = fill(TEMPLATE, p, r, None)
        check(turns, spans)
        for s in spans:
            assert turns[s["turn"]][s["start"]:s["end"]] == p[s["label"]]

def test_rules_catch_every_variant():
    f = IdFactory(5); missed = {}
    for v in VARIANTS:
      for key in VARIANT_OK[v]:
        for i in range(60):
            p = f.profile(i); r = random.Random(i)
            turns, spans = fill(["Here you go: {{%s}} thanks" % key], p, r, v)
            for s in spans:
                if s["variant"] and not covered(turns, s):
                    missed.setdefault((v, s["label"]), []).append(turns[s["turn"]][s["start"]:s["end"]])
    assert not missed, {k: v[:2] for k, v in missed.items()}

def test_split_keeps_spans_valid():
    f = IdFactory(9)
    for i in range(50):
        p = f.profile(i); r = random.Random(i)
        turns, spans = fill(TEMPLATE, p, r, None)
        res = split_across_turns(turns, spans, r)
        assert res
        t2, s2 = res
        check(t2, s2)
        assert sum(1 for s in s2 if s["variant"] == "split") == 2
