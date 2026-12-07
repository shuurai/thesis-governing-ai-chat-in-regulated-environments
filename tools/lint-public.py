#!/usr/bin/env python3
"""Public-safety check: this repository is public.

Fails (exit 1) when tracked text files contain
  * any term from .private-terms (gitignored, one plain term or `re:<regex>` per line,
    '#' for comments) — put internal code names, hostnames, customer names, etc. there;
  * things that look like secrets (private keys, common API key shapes).

Run: python3 tools/lint-public.py   (also runs in CI and in the pre-commit hook)
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT_EXT = {".md", ".yaml", ".yml", ".bib", ".tex", ".lua", ".py", ".sh", ".txt",
            ".csv", ".json", ".jsonl", ".toml", ""}
SKIP = {"tools/lint-public.py"}

SECRET_PATTERNS = {
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "AWS key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "API key (sk-)": re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    "Slack token": re.compile(r"\bxox[abpors]-[A-Za-z0-9\-]{10,}\b"),
}


def tracked_files():
    try:
        out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout
        return [ROOT / f for f in out.splitlines() if f]
    except Exception:
        return [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]


def load_terms():
    f = ROOT / ".private-terms"
    terms = []
    if f.exists():
        for raw in f.read_text(encoding="utf-8").splitlines():
            s = raw.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("re:"):
                terms.append((s, re.compile(s[3:], re.I)))
            else:
                terms.append((s, re.compile(r"(?<!\w)" + re.escape(s) + r"(?!\w)", re.I)))
    return terms


def main() -> int:
    terms = load_terms()
    if not terms:
        print("note: no .private-terms file — only secret patterns are checked "
              "(copy .private-terms.example to .private-terms)")
    hits = 0
    for p in tracked_files():
        rel = p.relative_to(ROOT).as_posix()
        if rel in SKIP or rel == ".private-terms" or p.suffix.lower() not in TEXT_EXT:
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            for label, rx in list(SECRET_PATTERNS.items()) + [(f"private term '{t}'", r) for t, r in terms]:
                if rx.search(line):
                    hits += 1
                    print(f"{rel}:{n}: {label}")
    if hits:
        print(f"\n{hits} finding(s). Remove them before pushing to the public repository.")
        return 1
    print("public-safety check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
