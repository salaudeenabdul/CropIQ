import json
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app import gemini_service
from app.main import app
from app.schemas import CropProfile


client = TestClient(app)


def test_translation_prompt_names_target_language_and_preserves_order(monkeypatch):
    captured = {}

    def fake_generate(_client, contents, config, response_validator=None):
        captured["request"] = json.loads(contents)
        captured["instruction"] = config.system_instruction
        response = SimpleNamespace(text='{"translations":["Àwọn ewe ń yí àwọ̀ padà."]}')
        return response_validator(response.text) if response_validator else response

    monkeypatch.setattr(gemini_service, "_generate", fake_generate)

    result = gemini_service.translate_texts(["Leaves are changing color."], "yo")

    assert result == ["Àwọn ewe ń yí àwọ̀ padà."]
    assert captured["request"]["target_language"] == "Yorùbá"
    assert "into Yorùbá" in captured["instruction"]


def test_hausa_translation_prompt_names_target_language(monkeypatch):
    captured = {}

    def fake_generate(_client, contents, config, response_validator=None):
        captured["request"] = json.loads(contents)
        captured["instruction"] = config.system_instruction
        response = SimpleNamespace(text='{"translations":["Ganyen suna rawaya."]}')
        return response_validator(response.text) if response_validator else response

    monkeypatch.setattr(gemini_service, "_generate", fake_generate)

    result = gemini_service.translate_texts(["The leaves are yellow."], "ha")

    assert result == ["Ganyen suna rawaya."]
    assert captured["request"]["target_language"] == "Hausa"
    assert "into Hausa" in captured["instruction"]


def test_chat_and_scan_prompts_use_explicit_selected_language(monkeypatch):
    instructions = []

    def fake_generate(_client, contents, config, response_validator=None):
        instructions.append(config.system_instruction)
        if len(instructions) == 1:
            response = SimpleNamespace(text='{"reply":"Ìmọ̀ràn."}')
        else:
            response = SimpleNamespace(text='{"identified_issue":"Ewe","category":"unclear","confidence":"low","severity":"med"}')
        return response_validator(response.text) if response_validator else response

    monkeypatch.setattr(gemini_service, "_client", lambda _timeout: None)
    monkeypatch.setattr(gemini_service, "_generate", fake_generate)
    profile = CropProfile(crop="cassava", language="yo")

    gemini_service.chat({"message": "My leaves are yellow."}, profile)
    gemini_service.scan(b"image", "image/jpeg", profile)

    assert len(instructions) == 2
    assert all("Yorùbá" in instruction for instruction in instructions)


def test_hausa_chat_and_scan_prompts_use_selected_language(monkeypatch):
    instructions = []

    def fake_generate(_client, contents, config, response_validator=None):
        instructions.append(config.system_instruction)
        if len(instructions) == 1:
            response = SimpleNamespace(text='{"reply":"Shawara."}')
        else:
            response = SimpleNamespace(text='{"identified_issue":"Matsalar ganye","category":"unclear","confidence":"low","severity":"med"}')
        return response_validator(response.text) if response_validator else response

    monkeypatch.setattr(gemini_service, "_client", lambda _timeout: None)
    monkeypatch.setattr(gemini_service, "_generate", fake_generate)
    profile = CropProfile(crop="cassava", language="ha")

    gemini_service.chat({"message": "My leaves are yellow."}, profile)
    gemini_service.scan(b"image", "image/jpeg", profile)

    assert len(instructions) == 2
    assert all("Hausa" in instruction for instruction in instructions)


def test_translate_endpoint_returns_translations(monkeypatch):
    monkeypatch.setattr(
        "app.main.translate_texts",
        lambda texts, language: ["Àwọn ewe ń yí àwọ̀ padà." for _ in texts],
    )

    response = client.post(
        "/api/translate",
        json={"language": "yo", "texts": ["Leaves are changing color."]},
    )

    assert response.status_code == 200
    assert response.json()["translations"] == ["Àwọn ewe ń yí àwọ̀ padà."]


def test_translate_endpoint_accepts_hausa(monkeypatch):
    monkeypatch.setattr(
        "app.main.translate_texts",
        lambda texts, language: ["Ganyen suna rawaya." for _ in texts],
    )

    response = client.post(
        "/api/translate",
        json={"language": "ha", "texts": ["The leaves are yellow."]},
    )

    assert response.status_code == 200
    assert response.json()["translations"] == ["Ganyen suna rawaya."]


def test_translate_endpoint_surfaces_provider_failure(monkeypatch):
    def fail_translation(*_args, **_kwargs):
        raise RuntimeError("Simulated provider failure")

    monkeypatch.setattr("app.main.translate_texts", fail_translation)

    response = client.post(
        "/api/translate",
        json={"language": "yo", "texts": ["Leaves are changing color."]},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == "Unable to translate generated text"
