import httpx
import pytest

from app import translation_service


def test_azure_translates_yoruba_and_preserves_order(monkeypatch):
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return [
                {"translations": [{"text": "Àkọ́kọ́"}]},
                {"translations": [{"text": "Èkejì"}]},
            ]

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return FakeResponse()

    monkeypatch.setattr(translation_service, "AZURE_TRANSLATOR_KEY", "test-key")
    monkeypatch.setattr(translation_service, "AZURE_TRANSLATOR_REGION", "test-region")
    monkeypatch.setattr(translation_service.httpx, "post", fake_post)
    monkeypatch.setattr(
        translation_service.gemini_service,
        "translate_texts",
        lambda *_args: pytest.fail("Gemini should not be used when Azure succeeds"),
    )

    result = translation_service.translate_texts(["First", "Second"], "yo")

    assert result == ["Àkọ́kọ́", "Èkejì"]
    assert captured["url"].endswith("/translate")
    assert captured["params"] == {"api-version": "3.0", "to": "yo"}
    assert captured["json"] == [{"text": "First"}, {"text": "Second"}]
    assert captured["headers"]["Ocp-Apim-Subscription-Region"] == "test-region"


def test_azure_translates_hausa(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return [{"translations": [{"text": "Ganyen suna rawaya."}]}]

    captured = {}

    def fake_post(_url, **kwargs):
        captured.update(kwargs)
        return FakeResponse()

    monkeypatch.setattr(translation_service, "AZURE_TRANSLATOR_KEY", "test-key")
    monkeypatch.setattr(translation_service, "AZURE_TRANSLATOR_REGION", "test-region")
    monkeypatch.setattr(translation_service.httpx, "post", fake_post)
    monkeypatch.setattr(
        translation_service.gemini_service,
        "translate_texts",
        lambda *_args: pytest.fail("Gemini should not be used when Azure succeeds"),
    )

    assert translation_service.translate_texts(["The leaves are yellow."], "ha") == [
        "Ganyen suna rawaya."
    ]
    assert captured["params"] == {"api-version": "3.0", "to": "ha"}


def test_azure_timeout_falls_back_to_gemini(monkeypatch):
    monkeypatch.setattr(translation_service, "AZURE_TRANSLATOR_KEY", "test-key")
    monkeypatch.setattr(translation_service, "AZURE_TRANSLATOR_REGION", "test-region")
    monkeypatch.setattr(
        translation_service.httpx,
        "post",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(httpx.TimeoutException("timeout")),
    )
    monkeypatch.setattr(
        translation_service.gemini_service,
        "translate_texts",
        lambda texts, language: [f"{language}:{text}" for text in texts],
    )

    assert translation_service.translate_texts(["Leaves are yellow."], "yo") == [
        "yo:Leaves are yellow."
    ]


def test_azure_authentication_error_is_not_hidden_by_gemini_fallback(monkeypatch):
    response = httpx.Response(401, request=httpx.Request("POST", "https://azure.test"))
    monkeypatch.setattr(translation_service, "AZURE_TRANSLATOR_KEY", "test-key")
    monkeypatch.setattr(translation_service, "AZURE_TRANSLATOR_REGION", "test-region")

    class FakeResponse:
        def raise_for_status(self):
            raise httpx.HTTPStatusError("unauthorized", request=response.request, response=response)

    monkeypatch.setattr(translation_service.httpx, "post", lambda *_args, **_kwargs: FakeResponse())
    monkeypatch.setattr(
        translation_service.gemini_service,
        "translate_texts",
        lambda *_args: pytest.fail("Authentication errors should be reported, not hidden"),
    )

    with pytest.raises(httpx.HTTPStatusError):
        translation_service.translate_texts(["Leaves are yellow."], "yo")


def test_pidgin_uses_gemini_without_calling_azure(monkeypatch):
    monkeypatch.setattr(translation_service, "AZURE_TRANSLATOR_KEY", "test-key")
    monkeypatch.setattr(translation_service, "AZURE_TRANSLATOR_REGION", "test-region")
    monkeypatch.setattr(
        translation_service.httpx,
        "post",
        lambda *_args, **_kwargs: pytest.fail("Azure does not support Nigerian Pidgin"),
    )
    monkeypatch.setattr(
        translation_service.gemini_service,
        "translate_texts",
        lambda texts, language: [f"{language}:{text}" for text in texts],
    )

    assert translation_service.translate_texts(["How are the crops?"], "pcm") == [
        "pcm:How are the crops?"
    ]
