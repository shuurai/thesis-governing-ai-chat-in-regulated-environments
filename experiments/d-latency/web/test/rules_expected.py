"""Write rules-expected.json: the Python rule layer's detections and redactions on every turn of
conversations.jsonl, every free-form message of A2 and a few hand-written adversarial strings.
check-rules.mjs then runs the JavaScript port (../rules.js) on the same texts and must agree exactly.

    python experiments/d-latency/web/test/rules_expected.py && node experiments/d-latency/web/test/check-rules.mjs
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
from experiments.common.rules import detect, redact  # noqa: E402

DATA = ROOT / "experiments" / "data"
texts = [t for line in (DATA / "conversations.jsonl").read_text().splitlines() if line.strip() for t in json.loads(line)["turns"]]
for line in (DATA / "a2-freeform.jsonl").read_text().splitlines():
    if line.strip():
        r = json.loads(line)
        texts.append(r.get("text") or r.get("message") or (r.get("turns") or [""])[0])
texts += ["My HKID is A 1 2 3 4 5 6 ( 3 ) ok", "call nine one two three four five six seven eight",
          "card 4111​1111 1111 1111", "NW 1234 5678 9", "ｐｈｏｎｅ ９１２３ ４５６７",
          "IBAN GB82 WEST 1234 5698 7654 32", "dob 03/04/1985 and 12 March 1990", "CL-1234567 cl1234567",
          "+852 9123 4567 or 51234567", "O9I2 3456 nums 1O2", "emoji \U0001F600 then 9123 4567 after"]
out = []
for t in texts:
    spans = detect(t)
    out.append({"t": t, "spans": [[s.label, t[s.start:s.end]] for s in spans], "red": redact(t, spans)})
(HERE / "rules-expected.json").write_text(json.dumps(out, ensure_ascii=False))
print(len(out), "texts,", sum(len(o["spans"]) for o in out), "spans")
