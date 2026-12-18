import json
from types import SimpleNamespace

import pytest
from google.genai import errors

import app.gemini_service as gemini_service


class FakeModels:
    def __init__(self, fail_codes, responses=None):
        self.fail_codes = fail_codes
        self.responses = responses or []
        self.calls = []

    def generate_content(self, **kwargs):
        self.calls.append(kwargs["model"])
        call_index = len(self.calls) - 1
        if call_index < len(self.fail_codes):
            raise errors.ServerError(
                self.fail_codes[call_index],
                {"error": {"message": "simulated"}},
            )
        if call_index < len(self.responses):
            return self.responses[call_index]
        return "fallback response"


class FakeClient:
    def __init__(self, fail_codes, responses=None):
        self.models = FakeModels(fail_codes, responses)


@pytest.mark.parametrize("fail_code", [429, 503])
def test_transient_primary_failure_uses_fallback_model(monkeypatch, fail_code):
    monkeypatch.setattr(gemini_service, "GEMINI_MODEL", "primary-model")
    monkeypatch.setattr(gemini_service, "GEMINI_FALLBACK_MODEL", "fallback-model")
    monkeypatch.setattr(gemini_service, "GEMINI_SECONDARY_MODEL", "secondary-model")
    monkeypatch.setattr(gemini_service, "GEMINI_LOW_COST_MODEL", "low-cost-model")
    client = FakeClient([fail_code])

    response = gemini_service._generate(client, "test prompt", None)

    assert response == "fallback response"
    assert client.models.calls == ["primary-model", "fallback-model"]


def test_transient_primary_and_fallback_failures_use_low_cost_model(monkeypatch):
    monkeypatch.setattr(gemini_service, "GEMINI_MODEL", "primary-model")
    monkeypatch.setattr(gemini_service, "GEMINI_FALLBACK_MODEL", "gemini-3.8-flash")
    monkeypatch.setattr(gemini_service, "GEMINI_SECONDARY_MODEL", "gemini-3.6-flash")
    monkeypatch.setattr(
        gemini_service,
        "GEMINI_LOW_COST_MODEL",
        "gemini-3.5-flash-lite",
    )
    client = FakeClient([429, 503, 429])

    response = gemini_service._generate(client, "test prompt", None)

    assert response == "fallback response"
    assert client.models.calls == [
        "primary-model",
        "gemini-3.8-flash",
        "gemini-3.6-flash",
        "gemini-3.5-flash-lite",
    ]


def test_unavailable_model_does_not_block_later_fallbacks(monkeypatch):
    monkeypatch.setattr(gemini_service, "GEMINI_MODEL", "primary-model")
    monkeypatch.setattr(gemini_service, "GEMINI_FALLBACK_MODEL", "missing-model")
    monkeypatch.setattr(gemini_service, "GEMINI_SECONDARY_MODEL", "secondary-model")
    monkeypatch.setattr(gemini_service, "GEMINI_LOW_COST_MODEL", "low-cost-model")
    client = FakeClient([429, 404])

    response = gemini_service._generate(client, "test prompt", None)

    assert response == "fallback response"
    assert client.models.calls == [
        "primary-model",
        "missing-model",
        "secondary-model",
    ]


def test_invalid_structured_output_uses_next_model(monkeypatch):
    monkeypatch.setattr(gemini_service, "GEMINI_MODEL", "primary-model")
    monkeypatch.setattr(gemini_service, "GEMINI_FALLBACK_MODEL", "fallback-model")
    monkeypatch.setattr(gemini_service, "GEMINI_SECONDARY_MODEL", "secondary-model")
    monkeypatch.setattr(gemini_service, "GEMINI_LOW_COST_MODEL", "low-cost-model")
    client = FakeClient(
        [],
        [
            SimpleNamespace(text="not JSON"),
            SimpleNamespace(text='{"ok": true}'),
        ],
    )

    response = gemini_service._generate(
        client,
        "test prompt",
        None,
        response_validator=json.loads,
    )

    assert response == {"ok": True}
    assert client.models.calls == ["primary-model", "fallback-model"]


def test_non_transient_failure_does_not_retry(monkeypatch):
    monkeypatch.setattr(gemini_service, "GEMINI_MODEL", "primary-model")
    monkeypatch.setattr(gemini_service, "GEMINI_FALLBACK_MODEL", "fallback-model")
    monkeypatch.setattr(gemini_service, "GEMINI_SECONDARY_MODEL", "secondary-model")
    monkeypatch.setattr(gemini_service, "GEMINI_LOW_COST_MODEL", "low-cost-model")
    client = FakeClient([400])

    with pytest.raises(errors.APIError):
        gemini_service._generate(client, "test prompt", None)

    assert client.models.calls == ["primary-model"]
