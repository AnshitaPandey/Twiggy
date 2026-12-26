"""Gemini, Groq and Cohere through their OpenAI-compatible endpoints, with strict quotas."""
import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Awaitable, Callable, Optional

from app.genie.rules import adapt_messages


@dataclass(frozen=True)
class Provider:
    name: str
    url: str
    key: str
    model: str
    per_minute: int
    per_day: int
    per_month: int
    extra: dict = field(default_factory=dict)


class LLMUnavailable(Exception):
    pass


Post = Callable[[str, dict, dict], Awaitable[tuple[int, dict, dict]]]


async def http_post(url: str, headers: dict, body: dict) -> tuple[int, dict, dict]:
    import httpx

    async with httpx.AsyncClient(timeout=45) as client:
        response = await client.post(url, headers=headers, json=body)
    try:
        data = response.json()
    except ValueError:
        data = {}
    return response.status_code, data if isinstance(data, dict) else {}, dict(response.headers)


def token_usage(model: str, data: dict) -> dict:
    """Tokens billed for one call. total - prompt also covers hidden thinking tokens."""
    usage = data.get("usage") or {}
    prompt = usage.get("prompt_tokens") or 0
    output = max(usage.get("completion_tokens") or 0, (usage.get("total_tokens") or 0) - prompt)
    return {"model": model, "prompt_tokens": prompt, "output_tokens": output}


class Router:
    """Tries providers in order. Never retries the same one inside a request."""

    def __init__(self, providers: list[Provider], usage_file: str, post: Post = http_post) -> None:
        self.providers = [p for p in providers if p.key]
        self.usage_file = Path(usage_file)
        self.post = post
        self.recent: dict[str, list[float]] = {}
        self.cooldown: dict[str, float] = {}
        self.last_errors: dict[str, str] = {}

    # Counts are saved to disk so a restart does not reset the daily and monthly caps.
    def _usage(self) -> dict:
        try:
            return json.loads(self.usage_file.read_text())
        except (OSError, ValueError):
            return {}

    def _used(self, usage: dict, name: str) -> tuple[int, int]:
        now = datetime.now(timezone.utc)
        return (
            usage.get(f"{name}:{now:%Y-%m-%d}", 0),
            usage.get(f"{name}:{now:%Y-%m}", 0),
        )

    def _count(self, name: str) -> None:
        now = datetime.now(timezone.utc)
        usage = self._usage()
        for key in (f"{name}:{now:%Y-%m-%d}", f"{name}:{now:%Y-%m}"):
            usage[key] = usage.get(key, 0) + 1
        self.usage_file.write_text(json.dumps(usage))
        self.recent.setdefault(name, []).append(time.monotonic())

    def _available(self, p: Provider) -> bool:
        now = time.monotonic()
        if self.cooldown.get(p.name, 0) > now:
            return False
        self.recent[p.name] = [t for t in self.recent.get(p.name, []) if now - t < 60]
        day, month = self._used(self._usage(), p.name)
        return len(self.recent[p.name]) < p.per_minute and day < p.per_day and month < p.per_month

    def status(self) -> list[dict]:
        usage = self._usage()
        return [
            {
                "provider": p.name,
                "model": p.model,
                "used_today": self._used(usage, p.name)[0],
                "daily_cap": p.per_day,
                "used_this_month": self._used(usage, p.name)[1],
                "monthly_cap": p.per_month,
                "available": self._available(p),
                "last_error": self.last_errors.get(p.name),
            }
            for p in self.providers
        ]

    async def chat(self, messages: list[dict], tools: list[dict]) -> tuple[dict, str]:
        for p in self.providers:
            if not self._available(p):
                continue
            body: dict[str, Any] = {
                "model": p.model,
                "messages": adapt_messages(messages, p.name),
                "tools": tools,
                "max_tokens": 900,
                **p.extra,
            }
            self._count(p.name)
            try:
                status, data, headers = await self.post(
                    p.url, {"Authorization": f"Bearer {p.key}"}, body
                )
                if status == 200:
                    message = {**data["choices"][0]["message"], "usage": token_usage(p.model, data)}
                    self.last_errors.pop(p.name, None)
                    return message, p.name
                self.last_errors[p.name] = f"HTTP {status}: {str(data)[:200]}"
                self.cooldown[p.name] = time.monotonic() + self._wait(status, headers)
            except Exception as error:  # network failure or unexpected response shape
                self.last_errors[p.name] = type(error).__name__
                self.cooldown[p.name] = time.monotonic() + 30
        raise LLMUnavailable(
            "No language model is available right now (rate limit or daily cap). Try again shortly."
        )

    @staticmethod
    def _wait(status: int, headers: dict) -> float:
        if status in {401, 403, 404}:
            return 3600  # wrong key or model: retrying only wastes quota
        try:
            return max(1.0, float(headers.get("retry-after", "")))
        except ValueError:
            return 60 if status == 429 else 20


def router_from_settings(s: Any) -> Router:
    available = {
        "gemini": Provider(
            "gemini",
            "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
            s.GEMINI_API_KEY or "", s.GEMINI_MODEL, 8, s.GEMINI_DAILY_CAP, 100_000,
            {"reasoning_effort": "low"},
        ),
        "groq": Provider(
            "groq",
            "https://api.groq.com/openai/v1/chat/completions",
            s.GROQ_API_KEY or "", s.GROQ_MODEL, 8, s.GROQ_DAILY_CAP, 100_000,
            {"temperature": 0.3, "reasoning_effort": "low"},
        ),
        "cohere": Provider(
            "cohere",
            "https://api.cohere.ai/compatibility/v1/chat/completions",
            s.COHERE_API_KEY or "", s.COHERE_MODEL, 8, s.COHERE_DAILY_CAP, s.COHERE_MONTHLY_CAP,
            {"temperature": 0.3},
        ),
    }
    order = [name.strip().lower() for name in s.LLM_ORDER.split(",")]
    return Router([available[n] for n in order if n in available], s.LLM_USAGE_FILE)