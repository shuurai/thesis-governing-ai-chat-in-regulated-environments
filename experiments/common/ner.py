"""A small on-device NER model, run in its published ONNX form with onnxruntime.

The model folder must contain config.json (id2label), tokenizer.json and one
.onnx file. Labels are mapped to the thesis's entity classes by keyword, and
the mapping actually used is written to the run manifest.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from .rules import Span

# model label keyword -> thesis class (Table 5.1). Order matters: first match wins.
LABEL_MAP = [
    (("username", "url", "ip_address"), "OTHER"),
    (("street", "address", "building", "city", "state", "zip", "postcode", "loc"), "ADDRESS"),
    (("person", "given", "surname", "first", "last", "name", "per"), "NAME"),
    (("email",), "EMAIL"), (("phone", "tel"), "PHONE"),
    (("card", "credit"), "CARD"), (("iban", "account", "bank", "routing", "financial"), "FINANCIAL"),
    (("date", "dob", "birth"), "DOB"),
    (("id", "passport", "ssn", "national", "social", "licen"), "ID"),
    (("org", "company", "employer"), "ORG"),
]


def map_label(raw: str) -> str | None:
    s = raw.lower().split("-", 1)[-1] if "-" in raw else raw.lower()
    if s in ("o", "outside"):
        return None
    for keys, out in LABEL_MAP:
        if any(k in s for k in keys):
            return out
    return "OTHER"


class OnnxNer:
    def __init__(self, folder: Path, name: str, onnx_file: str | None = None, threads: int = 1):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        folder = Path(folder)
        self.name = name
        cfg = json.loads((folder / "config.json").read_text())
        if "id2label" in cfg:
            self.id2label = {int(k): v for k, v in cfg["id2label"].items()}
        else:  # a plain list of tags, in output order
            tags = cfg.get("tags") or cfg.get("labels")
            if not isinstance(tags, list):
                raise ValueError(f"{folder}/config.json has no id2label, tags or labels")
            self.id2label = dict(enumerate(tags))
        self.max_tokens = int(cfg.get("window", cfg.get("max_length", 256)))
        self.tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.tok.no_padding()
        self.tok.enable_truncation(min(self.max_tokens, 512))
        self.truncated = 0
        # the published default file (onnx/model_q4.onnx for both candidates)
        default = folder / "onnx" / "model_q4.onnx"
        path = folder / onnx_file if onnx_file else (default if default.exists() else sorted(folder.rglob("*.onnx"))[0])
        self.onnx_path = path
        so = ort.SessionOptions()
        so.intra_op_num_threads = threads
        self.sess = ort.InferenceSession(str(path), so, providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.sess.get_inputs()}
        self.size_mb = sum(p.stat().st_size for p in path.parent.glob(path.name + "*")) / 1e6
        self.mapping = {v: map_label(v) for v in self.id2label.values()}
        self.last_ms = 0.0

    def detect(self, text: str) -> list[Span]:
        enc = self.tok.encode(text)
        if enc.overflowing:
            self.truncated += 1
        feeds = {"input_ids": np.array([enc.ids], dtype=np.int64)}
        if "attention_mask" in self.inputs:
            feeds["attention_mask"] = np.array([enc.attention_mask], dtype=np.int64)
        if "token_type_ids" in self.inputs:
            feeds["token_type_ids"] = np.zeros_like(feeds["input_ids"])
        t0 = time.perf_counter()
        logits = self.sess.run(None, feeds)[0][0]
        self.last_ms = (time.perf_counter() - t0) * 1000
        pred = logits.argmax(-1)
        spans: list[Span] = []
        cur = None
        for (a, b), p in zip(enc.offsets, pred):
            if a == b:  # special token
                cur = None
                continue
            raw = self.id2label[int(p)]
            lab = self.mapping[raw]
            begins = raw.upper().startswith("B-")
            if lab is None:
                cur = None
                continue
            if cur and cur.label == lab and not begins and a <= cur.end + 1:
                cur.end = b
            else:
                cur = Span(a, b, lab, self.name)
                spans.append(cur)
        return join_pieces(spans, text)


def join_pieces(spans: list[Span], text: str, max_gap: int = 3) -> list[Span]:
    """Join neighbouring spans of the same class separated only by spaces or
    punctuation ("Tai" + "Man", "91" + "23 4567"), as the models' own runtimes
    do before redacting."""
    out: list[Span] = []
    for s in sorted(spans, key=lambda x: x.start):
        if out and out[-1].label == s.label:
            gap = text[out[-1].end:s.start]
            if len(gap) <= max_gap and all(not c.isalnum() for c in gap):
                out[-1] = Span(out[-1].start, max(out[-1].end, s.end), s.label, s.source)
                continue
        out.append(s)
    return out
