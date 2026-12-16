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
    import os
    if os.environ.get("EXP_RUN_DIR_OUT"):  # tells exp.sh which folder this run used
        Path(os.environ["EXP_RUN_DIR_OUT"]).write_text(str(d))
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
        "usage": {k: (asdict(v) if hasattr(v, "__dataclass_fields__") else v) for k, v in usage.items()},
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


class Run:
    """A resumable run. The folder is created at the start and marked
    INCOMPLETE; every finished item is appended to progress.jsonl at once. If
    the run stops (network, laptop, provider), running the same command again
    continues in the same folder, skipping finished items, provided the code
    is at the same commit. finish() writes outputs.jsonl.gz in item order and
    removes the marker. Each session is logged in sessions.jsonl."""

    def __init__(self, experiment: str, settings: dict | None = None):
        import os
        self.experiment = experiment
        base = env.ROOT / "experiments" / (("runs/smoke/" + experiment) if env.is_smoke() else experiment + "/results")
        commit = git_state()["commit"][:7]
        open_runs = sorted(p.parent for p in base.glob("*/INCOMPLETE")) if base.exists() else []
        self.resumed = False
        if open_runs:
            last = open_runs[-1]
            if commit not in last.name:
                if os.environ.get("EXP_ABANDON") == "1":
                    (last / "INCOMPLETE").rename(last / "ABANDONED")
                    print(f"abandoned incomplete run {last.name}")
                else:
                    raise SystemExit(
                        f"An incomplete run exists from another commit: {last}\n"
                        f"Check out that commit to resume it, or set EXP_ABANDON=1 to abandon it and start afresh.")
            else:
                self.dir, self.resumed = last, True
        if not self.resumed:
            self.dir = results_dir(experiment)
            (self.dir / "INCOMPLETE").write_text("run in progress or interrupted; run the same command to resume\n")
        spec = self.dir / "run-settings.json"
        if self.resumed and spec.exists() and settings is not None:
            before = json.loads(spec.read_text())
            if before != json.loads(json.dumps(settings)):
                raise SystemExit(f"Cannot resume {self.dir.name}: settings differ.\nbefore: {before}\nnow:    {settings}\n"
                                 "Use the same command, or set EXP_ABANDON=1 after checking out another commit.")
        elif settings is not None:
            spec.write_text(json.dumps(settings, indent=2))
        out = os.environ.get("EXP_RUN_DIR_OUT")
        if out:
            Path(out).write_text(str(self.dir))
        self.progress = self.dir / "progress.jsonl"
        self.done: set[str] = set()
        if self.progress.exists():
            for line in self.progress.read_text().splitlines():
                if line.strip():
                    try:
                        self.done.add(json.loads(line)["key"])
                    except Exception:
                        pass  # a half-written last line from an interrupted write
        self.started = time.time()
        self._fh = open(self.progress, "a", encoding="utf-8")
        msg = f"resuming {self.dir.name}: {len(self.done)} items already done" if self.resumed else f"new run {self.dir.name}"
        print(msg, flush=True)

    def save(self, key: str, index: int, rows: list[dict]) -> None:
        import os
        self._fh.write(json.dumps({"key": key, "index": index, "rows": rows}, ensure_ascii=False) + "\n")
        self._fh.flush()
        os.fsync(self._fh.fileno())
        self.done.add(key)

    def end_session(self, usage: dict, status: str, error: str = "") -> None:
        from dataclasses import asdict, is_dataclass
        rec = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(self.started)),
               "ended_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "status": status,
               "error": error[:2000], "items_done": len(self.done), "commit": git_state()["describe"],
               "usage": {k: (asdict(v) if is_dataclass(v) else v) for k, v in usage.items()}}
        with open(self.dir / "sessions.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")

    def sessions(self) -> list[dict]:
        p = self.dir / "sessions.jsonl"
        return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []

    def finish(self) -> list[dict]:
        self._fh.close()
        items = {}
        for line in self.progress.read_text().splitlines():
            if line.strip():
                try:
                    d = json.loads(line)
                    items[d["key"]] = d
                except Exception:
                    pass
        rows = [r for d in sorted(items.values(), key=lambda d: d["index"]) for r in d["rows"]]
        write_jsonl_gz(self.dir / "outputs.jsonl.gz", rows)
        self.progress.unlink()
        (self.dir / "INCOMPLETE").unlink()
        return rows


def total_usage(sessions: list[dict]) -> dict:
    tot: dict = {}
    for s in sessions:
        for role, u in s.get("usage", {}).items():
            t = tot.setdefault(role, {})
            for k, v in u.items():
                if isinstance(v, (int, float)):
                    t[k] = t.get(k, 0) + v
    return tot


async def run_items(run: "Run", items: list, key, work, llm, label: str = "items") -> None:
    """Run work(item) for every item not yet done, saving each result as it
    finishes. Errors on single items are logged and leave the item undone (it
    is retried on resume); if any remain, the run stops with exit code 3."""
    import asyncio
    import sys
    from .llm import ProviderUnavailable
    todo = [(i, it) for i, it in enumerate(items) if key(it) not in run.done]
    print(f"{label}: {len(items)} in all, {len(items) - len(todo)} already done, {len(todo)} to do", flush=True)
    errors: list[str] = []
    finished = 0

    # a bounded number of items at a time, so each finishes (and is saved) soon
    # after it starts; with every item queued at once, all first calls ran
    # before any second call and nothing was saved for most of the run
    import os
    gate = asyncio.Semaphore(int(os.environ.get("EXP_ITEMS_AT_ONCE", 16)))

    async def one(i, it):
        async with gate:
            await _one(i, it)

    async def _one(i, it):
        nonlocal finished
        try:
            rows = await work(it)
        except ProviderUnavailable as e:
            errors.append(f"{key(it)}: {e}")
            return
        except Exception as e:
            errors.append(f"{key(it)}: {type(e).__name__}: {str(e)[:300]}")
            return
        run.save(key(it), i, rows if isinstance(rows, list) else [rows])
        finished += 1
        if finished % 25 == 0 or finished == len(todo):
            print(f"  {finished}/{len(todo)} done this session; estimated cost this session ${llm.total_cost():.2f}",
                  flush=True)

    try:
        await asyncio.gather(*(one(i, it) for i, it in todo))
    except BaseException as e:  # Ctrl-C or anything unexpected: keep what is done
        run.end_session(llm.usage, "interrupted", repr(e))
        raise
    if errors:
        run.end_session(llm.usage, "incomplete", "\n".join(errors[:20]))
        print(f"\n{len(errors)} {label} not finished (first: {errors[0]}).\n"
              f"Progress is saved in {run.dir}. Run the same command again to resume.", file=sys.stderr)
        sys.exit(3)
    run.end_session(llm.usage, "complete")
