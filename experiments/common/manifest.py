"""Run manifests: what produced a result, so every number can be traced."""
from __future__ import annotations

import gzip
import hashlib
import json
import platform
import subprocess
import time
from dataclasses import asdict
from pathlib import Path

from . import env


def git_state() -> dict:
    def run(*a):
        return subprocess.run(["git", *a], cwd=env.ROOT, capture_output=True, text=True).stdout.strip()
    return {"commit": run("rev-parse", "HEAD"), "describe": run("describe", "--tags", "--always", "--dirty"),
            # same scope as exp.sh check_clean: code, data and Chapter 3; recorded evidence excluded
            "dirty": bool(run("status", "--porcelain", "--", "experiments", "thesis/chapters/03-problem-statement.md",
                              ":!experiments/*/results/**", ":!experiments/*/failed-runs/**",
                              ":!experiments/runs/**", ":!experiments/RUNS.md").replace("__pycache__", "").strip())}


def file_hash(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def results_dir(experiment: str) -> Path:
    """One folder per run: <UTC date>-<UTC time>-<commit>. Full runs go to
    experiments/<x>/results/ (committed as evidence); smoke runs to
    experiments/runs/smoke/<x>/ (gitignored). A run never overwrites another."""
    g = git_state()
    run_id = f"{time.strftime('%Y%m%d-%H%M%S', time.gmtime())}-{g['commit'][:7]}" + ("-dirty" if g["dirty"] else "")
    base = env.ROOT / "experiments" / ("runs/smoke/" + experiment if env.is_smoke() else experiment + "/results")
    d = base / run_id
    d.mkdir(parents=True, exist_ok=False)
    return d


def write(out: Path, *, experiment: str, roles: dict, settings: dict, prompts: list[Path],
          usage: dict, started: float, extra: dict | None = None) -> None:
    m = {
        "experiment": experiment,
        "run_id": out.name,
        "kind": "smoke" if env.is_smoke() else "full",
        "command": " ".join(__import__("sys").argv),
        "git": git_state(),
        "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(started)),
        "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "roles": {k: v.spec for k, v in roles.items()},
        "settings": settings,
        "prompts": {str(Path(p).relative_to(env.ROOT)): file_hash(p) for p in prompts},
        "usage": {k: asdict(v) for k, v in usage.items()},
        "platform": {"python": platform.python_version(), "machine": platform.machine(),
                     "system": platform.system()},
    }
    if extra:
        m.update(extra)
    (out / "manifest.json").write_text(json.dumps(m, indent=2))


def write_jsonl_gz(path: Path, rows) -> None:
    with gzip.open(path, "wt", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    op = gzip.open if str(path).endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]
