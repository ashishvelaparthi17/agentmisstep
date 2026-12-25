"""Chat client for any OpenAI-compatible server (mlx_lm, vLLM, llama.cpp, Ollama...)."""

from __future__ import annotations

import asyncio
import json
import re
from typing import Any, Protocol

import httpx

from agentmisstep.world import Json

RETRYABLE = {408, 429, 500, 502, 503, 504}


class ChatModel(Protocol):
    async def chat(self, messages: list[Json], tools: list[Json]) -> Json:
        """Return an assistant message: {"content": str, "tool_calls": [...]}."""
        ...


class OpenAIChat:
    def __init__(
        self,
        base_url: str,
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 400,
        api_key: str | None = None,
        timeout_s: float = 300.0,
    ) -> None:
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        self._http = httpx.AsyncClient(
            base_url=base_url.rstrip("/"), timeout=timeout_s, headers=headers
        )

    async def chat(self, messages: list[Json], tools: list[Json]) -> Json:
        payload = {
            "model": self.model,
            "messages": messages,
            "tools": tools,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }
        body = await self._post(payload)
        message = body["choices"][0]["message"]
        content = message.get("content") or ""
        calls = message.get("tool_calls") or calls_in_text(content)
        return {"role": "assistant", "content": content, "tool_calls": calls}

    async def _post(self, payload: Json, attempts: int = 4) -> Any:
        for attempt in range(attempts):
            last = attempt == attempts - 1
            try:
                resp = await self._http.post("/chat/completions", json=payload)
                if resp.status_code not in RETRYABLE or last:
                    resp.raise_for_status()
                    return resp.json()
            except httpx.TransportError:
                if last:
                    raise
            await asyncio.sleep(0.5 * 2**attempt)
        raise RuntimeError("unreachable")

    async def close(self) -> None:
        await self._http.aclose()


def calls_in_text(text: str) -> list[Json]:
    """Small models sometimes write a tool call as plain JSON. Accept it instead of failing them
    on formatting, which is not what this project measures."""
    decoder = json.JSONDecoder()
    calls: list[Json] = []
    pos = 0
    while (match := re.compile(r"\{").search(text, pos)) is not None:
        try:
            obj, end = decoder.raw_decode(text, match.start())
        except json.JSONDecodeError:
            pos = match.start() + 1
            continue
        pos = end
        if isinstance(obj, dict) and isinstance(obj.get("name"), str) and "arguments" in obj:
            args = obj["arguments"]
            calls.append(
                {
                    "id": f"text_{len(calls)}",
                    "type": "function",
                    "function": {
                        "name": obj["name"],
                        "arguments": args if isinstance(args, str) else json.dumps(args),
                    },
                }
            )
    return calls
