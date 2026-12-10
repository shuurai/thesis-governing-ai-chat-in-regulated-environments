"""Load .env.local from the repository root and resolve model roles."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]

PROVIDERS = {
    "deepseek": {"base_url": "https://api.deepseek.com", "key": "DEEPSEEK_API_KEY"},
    "openrouter": {"base_url": "https://openrouter.ai/api/v1", "key": "OPENROUTER_API_KEY"},
    # a local or LAN Ollama server (OpenAI-compatible endpoint); OLLAMA_BASE_URL overrides
    "ollama": {"base_url": "http://localhost:11434/v1", "key": "OLLAMA_API_KEY", "key_optional": True},
}


def base_url(provider: str) -> str:
    if provider == "ollama":
        return os.environ.get("OLLAMA_BASE_URL", PROVIDERS["ollama"]["base_url"]).rstrip("/")
    return PROVIDERS[provider]["base_url"]


@dataclass(frozen=True)
class Role:
    name: str
    provider: str
    model: str

    @property
    def spec(self) -> str:
        return f"{self.provider}:{self.model}"


def load() -> None:
    env = ROOT / ".env.local"
    if os.environ.get("EXP_FAKE") == "1" and not env.exists():  # offline smoke tests only
        load_dotenv(ROOT / ".env.example", override=False)
        os.environ["DEEPSEEK_API_KEY"] = os.environ.get("DEEPSEEK_API_KEY") or "fake"
        os.environ["OPENROUTER_API_KEY"] = os.environ.get("OPENROUTER_API_KEY") or "fake"
        return
    if not env.exists():
        raise SystemExit(f"{env} not found. Copy .env.example to .env.local and fill it in.")
    load_dotenv(env, override=False)


def role(name: str) -> Role:
    var = f"MODEL_{name.upper()}"
    spec = os.environ.get(var, "").strip()
    if ":" not in spec:
        raise SystemExit(f"{var} must be provider:model, got {spec!r}")
    provider, model = spec.split(":", 1)
    if provider not in PROVIDERS:
        raise SystemExit(f"{var}: unknown provider {provider!r}; use one of {list(PROVIDERS)}")
    if PROVIDERS[provider].get("key_optional"):
        os.environ.setdefault(PROVIDERS[provider]["key"], "ollama")  # required by the client, ignored by Ollama
    if not os.environ.get(PROVIDERS[provider]["key"]):
        raise SystemExit(f"{PROVIDERS[provider]['key']} is empty in .env.local")
    return Role(name, provider, model)


def judge_and_answer() -> tuple[Role, Role]:
    """The answering model and the judge must differ (Chapter 3)."""
    a, j = role("answer"), role("judge")
    if a.model == j.model:
        raise SystemExit(f"MODEL_ANSWER and MODEL_JUDGE are the same model ({a.model}); Chapter 3 requires different models.")
    return a, j


def second_judge() -> Role | None:
    """MODEL_JUDGE2: an optional second judge for the agreement check after
    Experiment C (decision D11). It must differ from the answer model and the
    first judge."""
    if not os.environ.get("MODEL_JUDGE2", "").strip():
        return None
    j2, a, j = role("judge2"), role("answer"), role("judge")
    if j2.model in (a.model, j.model):
        raise SystemExit(f"MODEL_JUDGE2 ({j2.model}) must differ from the answer model and the first judge")
    return j2


def max_cost() -> float:
    return float(os.environ.get("EXPERIMENT_MAX_COST_USD", "20"))


def data_dir() -> Path:
    """Generated datasets. Full runs use experiments/data (committed); smoke runs
    set EXP_DATA_DIR to a scratch folder so they never overwrite the real data."""
    d = Path(os.environ.get("EXP_DATA_DIR", ROOT / "experiments" / "data"))
    if not d.is_absolute():
        d = ROOT / d
    d.mkdir(parents=True, exist_ok=True)
    return d


def is_smoke() -> bool:
    return os.environ.get("EXP_SMOKE") == "1" or os.environ.get("EXP_FAKE") == "1"

