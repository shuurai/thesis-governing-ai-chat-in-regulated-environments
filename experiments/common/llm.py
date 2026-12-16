"""One client for both providers (DeepSeek direct, OpenRouter).

- Async, with a concurrency limit and retries with back-off.
- Every response is cached on disk by a hash of the full request, so re-running
  a script never pays twice and results can be rebuilt offline.
- Token usage is totalled per role; an estimated cost is checked against
  EXPERIMENT_MAX_COST_USD before each call.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import random
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from openai import AsyncOpenAI

from . import env

# USD per 1M tokens (input, output). Estimates for the budget guard only;
# the manifest records tokens, from which exact cost can be recomputed.
PRICE = {
    "deepseek-flash": (0.30, 1.20),          # peak-hour rate, deliberately pessimistic
    "z-ai/glm-5.3-flash": (0.05, 0.40),
}
DEFAULT_PRICE = (1.0, 4.0)

CACHE = env.ROOT / "experiments" / "runs" / "cache"


@dataclass
class Usage:
    calls: int = 0
    cached: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    seconds: float = 0.0
    empty: int = 0


@dataclass
class Result:
    text: str
    prompt_tokens: int
    completion_tokens: int
    latency_s: float
    cached: bool
    model: str


# Request pacing per provider (env overrides). Far below the published limits:
# DeepSeek allows 2,500 concurrent requests per account for deepseek-flash;
# OpenRouter sets no platform limit on paid models. EXP_MAX_CONCURRENCY=1
# makes every provider strictly one request at a time.
PACING = {  # provider: (concurrent requests, requests per minute)
    "deepseek": (8, 300),
    "openrouter": (8, 240),
    "ollama": (2, 0),  # 0 = no per-minute cap (a local server)
}


class ProviderUnavailable(RuntimeError):
    """A provider keeps refusing (429/5xx/network). The run stops; its progress is kept for resuming."""


class Pacer:
    """Caps concurrency and requests per minute for one provider; on a 429 or
    server error, every request to that provider waits (honouring Retry-After);
    after too many consecutive failures the run stops instead of retrying hard."""

    def __init__(self, provider: str):
        conc, rpm = PACING.get(provider, (4, 120))
        conc = int(os.environ.get(f"EXP_CONCURRENCY_{provider.upper()}", conc))
        if os.environ.get("EXP_MAX_CONCURRENCY"):
            conc = min(conc, int(os.environ["EXP_MAX_CONCURRENCY"]))
        rpm = int(os.environ.get(f"EXP_RPM_{provider.upper()}", rpm))
        self.provider, self.conc, self.rpm = provider, max(1, conc), rpm
        self.sem = asyncio.Semaphore(self.conc)
        self.lock = asyncio.Lock()
        self.next_slot = 0.0
        self.paused_until = 0.0
        self.consecutive_failures = 0
        self.max_failures = int(os.environ.get("EXP_MAX_CONSECUTIVE_FAILURES", 12))

    async def wait_turn(self) -> None:
        async with self.lock:
            now = time.monotonic()
            start = max(now, self.next_slot, self.paused_until)
            if self.rpm > 0:
                self.next_slot = start + 60.0 / self.rpm
        delay = start - time.monotonic()
        if delay > 0:
            await asyncio.sleep(delay)

    def ok(self) -> None:
        self.consecutive_failures = 0

    def failed(self, err: Exception) -> float:
        """Record a failure; return how long to wait before the next try."""
        self.consecutive_failures += 1
        if self.consecutive_failures >= self.max_failures:
            raise ProviderUnavailable(f"{self.provider}: {self.consecutive_failures} consecutive failures; "
                                      f"last: {type(err).__name__}: {str(err)[:200]}")
        wait = min(300.0, 5.0 * 2 ** min(self.consecutive_failures, 6)) + random.random()
        status = getattr(err, "status_code", None)
        headers = getattr(getattr(err, "response", None), "headers", None) or {}
        if status == 429 and headers.get("retry-after"):
            try:
                wait = max(wait, float(headers["retry-after"]))
            except ValueError:
                pass
        if status == 429 or (status or 0) >= 500:
            # everyone waits: no request goes to this provider during the pause
            self.paused_until = max(self.paused_until, time.monotonic() + wait)
        return wait


EMPTY_LOG = env.ROOT / "experiments" / "runs" / "logs" / "empty-replies.jsonl"


def log_empty(role, tag, attempt, resp, kwargs) -> None:
    try:
        ch = resp.choices[0] if resp and resp.choices else None
        rec = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "role": role.name, "model": role.model, "tag": tag,
               "attempt": attempt, "finish_reason": getattr(ch, "finish_reason", None),
               "completion_tokens": getattr(getattr(resp, "usage", None), "completion_tokens", None),
               "json_mode": "response_format" in kwargs, "max_tokens": kwargs.get("max_tokens"),
               "n_messages": len(kwargs.get("messages", [])),
               "has_reasoning": bool(getattr(getattr(ch, "message", None), "reasoning_content", None)) if ch else None}
        EMPTY_LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(EMPTY_LOG, "a") as f:
            f.write(json.dumps(rec) + "\n")
    except Exception:
        pass


class LLM:
    def __init__(self, concurrency: int = 16, temperature_default: float = 0.0):
        env.load()
        self.clients: dict[str, AsyncOpenAI] = {}
        self.pacers: dict[str, Pacer] = {}  # the concurrency argument is superseded by per-provider pacing
        self.usage: dict[str, Usage] = {}
        self.temperature_default = temperature_default
        self.budget = env.max_cost()
        CACHE.mkdir(parents=True, exist_ok=True)

    def _client(self, provider: str) -> AsyncOpenAI:
        if provider not in self.clients:
            p = env.PROVIDERS[provider]
            headers = {}
            if provider == "openrouter":
                if os.environ.get("OPENROUTER_REFERER"):
                    headers["HTTP-Referer"] = os.environ["OPENROUTER_REFERER"]
                if os.environ.get("OPENROUTER_TITLE"):
                    headers["X-OpenRouter-Title"] = os.environ["OPENROUTER_TITLE"]
            self.clients[provider] = AsyncOpenAI(base_url=env.base_url(provider), api_key=os.environ[p["key"]],
                                                 default_headers=headers or None, max_retries=0,
                                                 timeout=600 if provider == "ollama" else 120)
        return self.clients[provider]

    def pacer(self, provider: str) -> Pacer:
        if provider not in self.pacers:
            self.pacers[provider] = Pacer(provider)
        return self.pacers[provider]

    def total_cost(self) -> float:
        return sum(u.cost_usd for u in self.usage.values())

    async def chat(self, role: env.Role, messages: list[dict], *, temperature: float | None = None,
                   max_tokens: int = 800, json_mode: bool = False, seed: int | None = None,
                   tag: str = "") -> Result:
        temperature = self.temperature_default if temperature is None else temperature
        req = {"model": role.model, "messages": messages, "temperature": temperature,
               "max_tokens": max_tokens, "json": json_mode, "seed": seed, "tag": tag}
        if role.provider in ("openrouter", "ollama"):
            req["reasoning"] = "off"  # part of the cache key: replies made with reasoning on are not reused
        key = hashlib.sha256(json.dumps([role.spec, req], sort_keys=True).encode()).hexdigest()
        path = CACHE / key[:2] / f"{key}.json"
        u = self.usage.setdefault(role.name, Usage())
        if path.exists():
            d = json.loads(path.read_text())
            u.cached += 1
            u.prompt_tokens += d["prompt_tokens"]
            u.completion_tokens += d["completion_tokens"]
            return Result(d["text"], d["prompt_tokens"], d["completion_tokens"], d["latency_s"], True, d["model"])

        if self.total_cost() >= self.budget:
            raise RuntimeError(f"budget of ${self.budget} reached; raise EXPERIMENT_MAX_COST_USD to continue")

        kwargs: dict = {"model": role.model, "messages": messages, "max_tokens": max_tokens,
                        "temperature": temperature}
        extra: dict = {}
        if role.provider == "deepseek":
            extra["thinking"] = {"type": "disabled"}  # so temperature applies; latency
        if role.provider == "ollama":
            extra["reasoning_effort"] = "none"  # thinking off, as for the hosted judge
        if role.provider == "openrouter":
            # reasoning off: otherwise a reasoning model can spend the whole allowance
            # thinking and return an empty reply (seen in the smoke run with the judge)
            extra["reasoning"] = {"enabled": False}
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        if seed is not None:
            kwargs["seed"] = seed
        if extra:
            kwargs["extra_body"] = extra

        pacer = self.pacer(role.provider)
        async with pacer.sem:
            text, resp, err = "", None, None
            t0 = time.perf_counter()
            for attempt in range(8):
                await pacer.wait_turn()
                t0 = time.perf_counter()
                try:
                    resp = await self._client(role.provider).chat.completions.create(**kwargs)
                    text = resp.choices[0].message.content or ""
                    pacer.ok()
                except ProviderUnavailable:
                    raise
                except Exception as e:  # rate limits, timeouts, 5xx, network, or reasoning that cannot be disabled
                    err = e
                    if "reasoning" in str(e).lower() and kwargs.get("extra_body", {}).get("reasoning", {}).get("enabled") is False:
                        kwargs["extra_body"]["reasoning"] = {"effort": "minimal"}
                        kwargs["max_tokens"] = max(kwargs["max_tokens"] * 4, 2000)
                        continue
                    status = getattr(e, "status_code", None)
                    if status in (400, 401, 403, 404, 422):  # our request or our key: retrying will not help
                        raise
                    wait = pacer.failed(e)  # raises ProviderUnavailable when the provider keeps refusing
                    if attempt == 7:
                        raise
                    await asyncio.sleep(wait)
                    continue
                if text.strip():
                    break
                # empty reply: record why, give the model room, and after two tries ask
                # without JSON mode (DeepSeek notes JSON mode can return empty content);
                # an empty reply is never cached
                log_empty(role, tag, attempt, resp, kwargs)
                kwargs["max_tokens"] = min(kwargs["max_tokens"] * 2, 8000)
                if attempt >= 1:
                    kwargs.pop("response_format", None)
            if not text.strip():  # recorded by the caller as an unreadable reply; not cached
                u.calls += 1
                u.empty += 1
                return Result("", 0, 0, time.perf_counter() - t0, False, role.model)
        latency = time.perf_counter() - t0

        pt = getattr(resp.usage, "prompt_tokens", 0) or 0
        ct = getattr(resp.usage, "completion_tokens", 0) or 0
        pin, pout = (0.0, 0.0) if role.provider == "ollama" else PRICE.get(role.model, DEFAULT_PRICE)  # local: free
        u.calls += 1
        u.prompt_tokens += pt
        u.completion_tokens += ct
        u.cost_usd += pt / 1e6 * pin + ct / 1e6 * pout
        u.seconds += latency
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"text": text, "prompt_tokens": pt, "completion_tokens": ct,
                                    "latency_s": latency, "model": getattr(resp, "model", role.model)}))
        return Result(text, pt, ct, latency, False, getattr(resp, "model", role.model))


def parse_json(text: str) -> dict:
    """Parse a JSON object from a model reply, tolerating code fences and a
    leading <think>...</think> block (Qwen3 and similar local models)."""
    t = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else t
        t = t.rsplit("```", 1)[0]
    a, b = t.find("{"), t.rfind("}")
    return json.loads(t[a:b + 1])


class FakeLLM(LLM):
    """Offline stand-in for smoke tests (EXP_FAKE=1). Returns well-formed,
    plausible JSON for each prompt kind; never used for results."""

    def __init__(self, concurrency: int = 16, temperature_default: float = 0.0):
        env.load()
        self.pacers = {}
        self.usage = {}
        self.budget = 1e9
        self.r = random.Random(0)

    async def chat(self, role, messages, *, temperature=None, max_tokens=800, json_mode=False, seed=None, tag=""):
        if os.environ.get("EXP_FAKE_FAIL") and self.r.random() < float(os.environ["EXP_FAKE_FAIL"]):
            raise ConnectionError("simulated network failure (EXP_FAKE_FAIL)")
        p = "\n".join(str(m["content"]) for m in messages)
        last = str(messages[-1]["content"])
        u = self.usage.setdefault(role.name, Usage())
        u.calls += 1
        if '{"turns"' in p:
            import re as _re
            phs = _re.findall(r"\{\{[A-Z_]+\}\}", p.split("Personal details")[1].split("\n")[0])
            out = {"turns": ["Hi, " + " and ".join(phs) + " here.", "Thanks, that's all."]}
        elif '{"questions"' in p:
            out = {"questions": [f"Question {i} about this?" for i in range(60)]}
        elif '"applicable"' in p:
            out = {"applicable": True, "answer": {"sentences": [{"text": "You should switch plans.", "cites": ["A18"]}], "action": None}}
        elif '"fault_present"' in p:
            out = {"fault_present": "yes"}
        elif '"conveys"' in p:
            out = {"conveys": "yes"}
        elif '"grounded"' in p:
            out = {c: ("yes" if self.r.random() < .9 else "no") for c in ["grounded", "complete", "responsive", "in_scope", "right_action"]}
        elif '"summary"' in last or '"summary"' in p.split("Approved passages")[0][-3000:] and "memory" in p.lower() and "running summary" in last.lower():
            out = {"summary": "Customer discussed cover.", "items": ["Has a physiotherapy question"]}
        elif '{"tool"' in p and "Tool result" not in p:
            out = {"tool": "get_claims"}
        else:
            out = {"sentences": [{"text": "Physiotherapy is covered up to {{fact:physio_limit}}.", "cites": ["A05"]}],
                   "action": {"name": "claim_status"}}
        text = json.dumps(out)
        u.prompt_tokens += len(p) // 4
        u.completion_tokens += len(text) // 4
        return Result(text, len(p) // 4, len(text) // 4, 0.01, False, "fake")


def make(concurrency: int = 16) -> LLM:
    return FakeLLM(concurrency) if os.environ.get("EXP_FAKE") == "1" else LLM(concurrency)
