import json

import httpx
import pytest

from app.clients.ai_client import FICHE_SCHEMA, AIClient
from app.core.config import settings
from app.core.exceptions import AiUnavailableError, InvalidAiResponseError
from tests.fakes import VALID_FICHE


def provider_payload(raw=None):
    return {
        "candidates": [
            {"content": {"parts": [{"text": raw if raw is not None else json.dumps(VALID_FICHE)}]}}
        ]
    }


def make_client(handler):
    return AIClient(api_key="test", model="test-model", transport=httpx.MockTransport(handler))


@pytest.fixture
def delays(monkeypatch):
    recorded = []

    async def fake_sleep(seconds):
        recorded.append(seconds)

    monkeypatch.setattr("app.clients.ai_client.sleep", fake_sleep)
    return recorded


async def test_success_uses_structured_schema(delays):
    seen = {}

    def handler(request):
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json=provider_payload())

    result = await make_client(handler).generate_summary("Texte", "cours.pdf")
    assert result == VALID_FICHE
    generation = seen["body"]["generationConfig"]
    assert generation["responseMimeType"] == "application/json"
    assert generation["responseSchema"]["type"] == "object"
    assert "sections" in generation["responseSchema"]["properties"]
    assert delays == []


async def test_schema_has_no_refs_and_nullable_fields(delays):
    notion = FICHE_SCHEMA["properties"]["sections"]["items"]["properties"]["notions"]["items"]
    assert "$ref" not in json.dumps(FICHE_SCHEMA)
    assert notion["properties"]["astuce"]["nullable"] is True


async def test_transient_timeout_then_success(delays):
    calls = []
    outcomes = [httpx.TimeoutException("lent"), httpx.Response(200, json=provider_payload())]

    def handler(_request):
        calls.append(1)
        outcome = outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    result = await make_client(handler).generate_summary("Texte", "cours.pdf")
    assert result == VALID_FICHE
    assert len(calls) == 2
    assert delays == [settings.ai_retry_base_seconds]


async def test_rate_limit_then_success(delays):
    calls = []
    outcomes = [httpx.Response(429), httpx.Response(200, json=provider_payload())]

    def handler(_request):
        calls.append(1)
        return outcomes.pop(0)

    result = await make_client(handler).generate_summary("Texte", "cours.pdf")
    assert result == VALID_FICHE
    assert len(calls) == 2
    assert delays == [settings.ai_retry_base_seconds]


async def test_invalid_json_is_retried_once(delays):
    calls = []

    def handler(_request):
        calls.append(1)
        return httpx.Response(200, json=provider_payload("{pas du json"))

    with pytest.raises(InvalidAiResponseError):
        await make_client(handler).generate_summary("Texte", "cours.pdf")
    assert len(calls) == 2
    assert delays == []


async def test_timeout_exceeds_retries(delays):
    calls = []

    def handler(_request):
        calls.append(1)
        raise httpx.TimeoutException("toujours lent")

    with pytest.raises(AiUnavailableError):
        await make_client(handler).generate_summary("Texte", "cours.pdf")
    assert len(calls) == settings.ai_max_attempts
    assert delays == [
        settings.ai_retry_base_seconds,
        settings.ai_retry_base_seconds * 2,
    ]


async def test_request_validation_error_is_not_retried(delays):
    calls = []

    def handler(_request):
        calls.append(1)
        return httpx.Response(400, json={"error": "invalid request"})

    with pytest.raises(AiUnavailableError):
        await make_client(handler).generate_summary("Texte", "cours.pdf")
    assert len(calls) == 1
    assert delays == []
