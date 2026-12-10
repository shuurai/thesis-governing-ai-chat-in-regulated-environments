"""Check model access: one tiny call per role. Prints which providers answer,
never the keys. Usage: python -m experiments.common.ping"""
from __future__ import annotations

import asyncio
import os

from . import env
from .llm import LLM


async def main() -> None:
    env.load()
    for k in ("DEEPSEEK_API_KEY", "OPENROUTER_API_KEY"):
        print(f"{k}: {'set' if os.environ.get(k) else 'MISSING'}")
    llm = LLM(concurrency=3)
    roles = [env.role("generator")] + list(env.judge_and_answer())
    j2 = env.second_judge()
    if j2:
        roles.append(j2)
    ok = True
    for r in roles:
        try:
            res = await llm.chat(r, [{"role": "user", "content": 'Reply with JSON only: {"ok": true}'}],
                                 max_tokens=20, json_mode=True, tag="ping")
            print(f"{r.name:9} {r.spec:40} OK   {res.latency_s:.2f}s  model={res.model}  reply={res.text.strip()[:40]}")
        except Exception as e:  # report and carry on to the next role
            ok = False
            print(f"{r.name:9} {r.spec:40} FAIL {type(e).__name__}: {str(e)[:200]}")
    print("ALL OK" if ok else "SOME ROLES FAILED")


if __name__ == "__main__":
    asyncio.run(main())
