import json

import httpx
import pytest

from writecoach.grok_client import GrokClient


def make_client(reply: dict | str, status: int = 200, seen: list | None = None) -> GrokClient:
    content = reply if isinstance(reply, str) else json.dumps(reply, ensure_ascii=False)

    def handler(request: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(json.loads(request.content))
        if status != 200:
            return httpx.Response(status, text="boom")
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    return GrokClient(api_key="test-key", transport=httpx.MockTransport(handler))


@pytest.fixture
def client_factory():
    return make_client
