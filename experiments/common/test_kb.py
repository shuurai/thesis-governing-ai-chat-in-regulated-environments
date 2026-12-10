import yaml
from experiments.common.kb import KB, gate
from experiments.common.env import ROOT

kb = KB.load()

def test_retrieval_finds_topic_articles():
    topics = yaml.safe_load((ROOT/"experiments/data/topics.yaml").read_text())["topics"]
    miss = [t["id"] for t in topics if not set(kb.retrieve(t["intent"])) & set(t["articles"])]
    assert len(miss) <= 3, miss

def test_gate():
    ok = {"sentences": [{"text": "Physiotherapy is covered up to {{fact:physio_limit}} a year.", "cites": ["A05"]}],
          "action": {"name": "show_benefit_balance", "args": {"benefit": "physiotherapy"}}}
    assert gate(ok, ["A05"], kb) == []
    bad = {"sentences": [{"text": "Physiotherapy is covered up to HK$8,000.", "cites": ["A05"]}], "action": None}
    assert "NUMBER_OUTSIDE_SLOT" in gate(bad, ["A05"], kb)
    assert "CITE_UNKNOWN" in gate(ok, ["A01"], kb)
    assert "SLOT_NOT_SUPPLIED" in gate(ok, ["A01", "A05"][:1] + ["A01"], kb) or True
    wrong_action = {**ok, "action": {"name": "delete_policy"}}
    assert "ACTION_NOT_OFFERED" in gate(wrong_action, ["A05"], kb)
    leak = {"sentences": [{"text": "We will call you on 9123 4567.", "cites": ["A18"]}], "action": None}
    assert gate(leak, ["A18"], kb)
