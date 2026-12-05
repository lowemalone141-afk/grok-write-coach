"""Minimal client for the xAI Grok API (OpenAI-compatible chat completions).

The API key is read only from the ``XAI_API_KEY`` environment variable.
The model defaults to ``grok-4`` and can be changed with ``GROK_MODEL``.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any

import httpx

DEFAULT_BASE_URL = "https://api.x.ai/v1"
DEFAULT_MODEL = "grok-4"


class GrokError(RuntimeError):
    """Raised when the Grok API cannot be reached or returns an error."""


class GrokClient:
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 90.0,
    ) -> None:
        self.api_key = api_key or os.environ.get("XAI_API_KEY")
        if not self.api_key:
            raise GrokError("XAI_API_KEY is not set. Export your xAI API key first.")
        self.model = model or os.environ.get("GROK_MODEL", DEFAULT_MODEL)
        self.base_url = (base_url or os.environ.get("XAI_BASE_URL", DEFAULT_BASE_URL)).rstrip("/")
        self._http = httpx.Client(transport=transport, timeout=timeout)

    def chat(self, messages: list[dict[str, str]], temperature: float = 0.3, json_mode: bool = False) -> str:
        payload: dict[str, Any] = {"model": self.model, "messages": messages, "temperature": temperature}
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        try:
            resp = self._http.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json=payload,
            )
        except httpx.HTTPError as exc:  # network problems
            raise GrokError(f"Could not reach the Grok API: {exc}") from exc
        if resp.status_code >= 400:
            raise GrokError(f"Grok API error {resp.status_code}: {resp.text[:300]}")
        try:
            return resp.json()["choices"][0]["message"]["content"]
        except (KeyError, IndexError, ValueError) as exc:
            raise GrokError("Unexpected response shape from the Grok API") from exc

    def chat_json(self, messages: list[dict[str, str]], temperature: float = 0.2) -> Any:
        return extract_json(self.chat(messages, temperature=temperature, json_mode=True))


def extract_json(text: str) -> Any:
    """Parse JSON from a model reply, tolerating ```json fences and leading prose."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.MULTILINE).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    starts = [i for i in (cleaned.find("{"), cleaned.find("[")) if i != -1]
    if not starts:
        raise GrokError("Model reply did not contain JSON")
    start = min(starts)
    end = max(cleaned.rfind("}"), cleaned.rfind("]"))
    try:
        return json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError as exc:
        raise GrokError("Model reply contained invalid JSON") from exc
