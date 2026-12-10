"""Experiment C, second judge (decision D11): agreement check.

Re-judges the answers and seeded-fault copies of a completed Experiment C run
with a second judge from a different developer (MODEL_JUDGE2, intended: Qwen3
served locally by Ollama), using the same prompt, criteria, number of runs and
temperature as the first judge. The deterministic gate is not repeated: its
reasons are copied from the source run. Pre-registered scope: every answer and
copy of the source run's first repetition (run 1 of 3); --all-runs judges all.

The second judge does not change the H3 verdict, which rests on the first
judge; analyse.py reports how far the two agree and what H3 would be under
the second judge.

Usage: python experiments/c-second-judge/run.py [--source <C results folder>] [--all-runs] [--limit N]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experiments.common import env, manifest  # noqa: E402
from experiments.common.judge import JUDGE_TEMPERATURE, M, PROMPT as JUDGE_PROMPT, judge  # noqa: E402
from experiments.common.kb import KB  # noqa: E402
from experiments.common.llm import make  # noqa: E402

C = "c-threshold-calibration"


def source_folder(arg: str | None) -> Path:
    if arg:
        p = Path(arg)
        return p if p.is_absolute() else env.ROOT / p
    base = env.ROOT / "experiments" / ("runs/smoke/" + C if env.is_smoke() else C + "/results")
    done = [p for p in sorted(base.glob("*/outputs.jsonl.gz")) if not (p.parent / "INCOMPLETE").exists()]
    if not done:
        raise SystemExit(f"No completed Experiment C run in {base}; run experiments/exp.sh c first.")
    return done[-1].parent


def model_identity(role) -> dict:
    """For a local model, record the exact weights served (Ollama digest)."""
    if role.provider != "ollama":
        return {"spec": role.spec}
    base = env.base_url("ollama").removesuffix("/v1")
    try:
        with urllib.request.urlopen(base + "/api/tags", timeout=10) as r:
            tags = json.load(r).get("models", [])
        m = next((t for t in tags if t.get("name") == role.model or t.get("model") == role.model), None)
        return {"spec": role.spec, "digest": m and m.get("digest"), "details": m and m.get("details"),
                "size": m and m.get("size")}
    except Exception as e:
        return {"spec": role.spec, "digest": None, "error": str(e)[:200]}


async def main(src_arg: str | None, all_runs: bool, limit: int | None) -> None:
    started = time.time()
    env.load()
    j2 = env.second_judge()
    if j2 is None:
        raise SystemExit("Set MODEL_JUDGE2 in .env.local, e.g. MODEL_JUDGE2=ollama:qwen3:32b")
    src = source_folder(src_arg)
    rows = manifest.read_jsonl(src / "outputs.jsonl.gz")
    questions = {q["id"]: q["question"] for q in manifest.read_jsonl(env.data_dir() / "questions.jsonl")}
    kb = KB.load()
    llm = make(4)

    items = []
    for r in rows:
        if not all_runs and r["run"] != 1:
            continue
        for k, at in enumerate(r["attempts"]):
            if at.get("verdict"):
                items.append({"qid": r["qid"], "tier": r["tier"], "run": r["run"], "attempt": k, "kind": "natural",
                              "provided": r["provided"], "answer": at["answer"]})
            tw = at.get("twin")
            if tw and tw.get("verdict"):
                items.append({"qid": r["qid"], "tier": r["tier"], "run": r["run"], "attempt": k, "kind": "twin",
                              "fault": tw["fault"], "provided": r["provided"], "answer": tw["answer"]})
    if limit:
        items = items[:limit]

    settings = {"source_run": src.name, "source_sha": manifest.file_hash(src / "outputs.jsonl.gz"),
                "scope": "all runs" if all_runs else "run 1", "limit": limit, "items": len(items),
                "judge2": j2.spec, "judge_temperature": JUDGE_TEMPERATURE, "judge_runs": M}
    run = manifest.Run("c-second-judge", settings)

    async def work(it):
        v = await judge(llm, j2, kb, questions[it["qid"]], it["provided"], it["answer"],
                        f"C2-r{it['run']}-{it['qid']}-a{it['attempt']}-{it['kind']}")
        return {k: it[k] for k in ("qid", "tier", "run", "attempt", "kind")} | {"fault": it.get("fault"), "verdict": v}

    await manifest.run_items(run, items, key=lambda it: f"r{it['run']}|{it['qid']}|a{it['attempt']}|{it['kind']}",
                             work=work, llm=llm, label="answers to re-judge")
    run.finish()
    sessions = run.sessions()
    manifest.write(run.dir, experiment="C2", roles={"judge2": j2}, settings=settings, prompts=[JUDGE_PROMPT],
                   usage=manifest.total_usage(sessions), started=started,
                   extra={"sessions": sessions, "judge2_model": model_identity(j2),
                          "source_folder": str(src.relative_to(env.ROOT)) if src.is_relative_to(env.ROOT) else str(src)})
    print(run.dir)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", help="Experiment C results folder (default: the latest completed one)")
    ap.add_argument("--all-runs", action="store_true", help="judge all three repetitions, not only run 1")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    asyncio.run(main(a.source, a.all_runs, a.limit))
