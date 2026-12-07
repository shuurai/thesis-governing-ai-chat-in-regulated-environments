#!/usr/bin/env python3
"""Writing progress per chapter.

Counts words *you* have written (guide blocks, comments, code and markers excluded)
and the open markers left in each file.

  python3 tools/status.py                 print the table
  python3 tools/status.py --write-readme  refresh the table in README.md
  python3 tools/status.py --check         exit 1 if README.md is out of date
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = sorted((ROOT / "thesis" / "chapters").glob("*.md")) + sorted(
    (ROOT / "thesis" / "appendices").glob("*.md"))
README = ROOT / "README.md"
START, END = "<!-- STATUS:START -->", "<!-- STATUS:END -->"

MARKERS = {
    "YOU WRITE": "write",
    "EXPERIMENT REQUIRED": "experiment",
    "DATA / SOURCE NEEDED": "source",
}
MARKER_RE = re.compile(r"\*\*\[(YOU WRITE|EXPERIMENT REQUIRED|DATA / SOURCE NEEDED)\]\*\*")


def strip_non_prose(text: str) -> str:
    out, depth, in_code = [], 0, False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if re.match(r"^:{3,}\s*\{?\.?guide", s):
            depth += 1
            continue
        if depth and re.match(r"^:{3,}\s*\S", s):
            depth += 1  # nested div inside a guide
            continue
        if depth and re.match(r"^:{3,}\s*$", s):
            depth -= 1
            continue
        if depth or re.match(r"^:{3,}", s):
            continue
        out.append(line)
    body = "\n".join(out)
    body = re.sub(r"<!--.*?-->", " ", body, flags=re.S)
    body = MARKER_RE.sub(" ", body)
    body = re.sub(r"\{[#.][^}]*\}", " ", body)          # header attributes
    body = re.sub(r"\[@[^\]]*\]", " ", body)            # citations
    body = re.sub(r"\\[a-zA-Z]+\{[^}]*\}", " ", body)   # \ref{...}
    body = re.sub(r"^#+\s.*$", " ", body, flags=re.M)   # headings
    return body


def words(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'’\-]*", text))


def title_of(text: str, path: Path) -> str:
    m = re.search(r"^#\s+(.+?)\s*(\{.*\})?\s*$", text, flags=re.M)
    return m.group(1) if m else path.stem


def rows():
    for p in SOURCES:
        text = p.read_text(encoding="utf-8")
        counts = {v: 0 for v in MARKERS.values()}
        for m in MARKER_RE.finditer(text):
            counts[MARKERS[m.group(1)]] += 1
        w = words(strip_non_prose(text))
        open_total = sum(counts.values())
        if open_total == 0:
            state = "drafted"
        elif w >= 50:
            state = "in progress"
        else:
            state = "not started"
        yield p.relative_to(ROOT).as_posix(), title_of(text, p), w, counts, state


def table() -> str:
    lines = [
        "| File | Chapter | Own words | Write | Experiment | Source | State |",
        "|---|---|---:|---:|---:|---:|---|",
    ]
    tw = tm = 0
    for path, title, w, c, state in rows():
        tw += w
        tm += sum(c.values())
        lines.append(f"| [`{Path(path).name}`]({path}) | {title} | {w} | {c['write']} | "
                     f"{c['experiment']} | {c['source']} | {state} |")
    lines.append(f"| | **Total** | **{tw}** | | | | **{tm} open markers** |")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-readme", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    t = table()
    if not (a.write_readme or a.check):
        print(t)
        return 0
    readme = README.read_text(encoding="utf-8")
    if START not in readme or END not in readme:
        print("README.md has no status markers", file=sys.stderr)
        return 1
    new = re.sub(re.escape(START) + r".*?" + re.escape(END),
                 START + "\n" + t + "\n" + END, readme, flags=re.S)
    if a.check:
        if new != readme:
            print("README status table is out of date: run `make status`", file=sys.stderr)
            return 1
        return 0
    README.write_text(new, encoding="utf-8")
    print("README.md status table updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
