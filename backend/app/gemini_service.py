import json
import logging
from collections.abc import Callable
from functools import lru_cache
from typing import TypeVar

import httpx
from pydantic import ValidationError
from google import genai
from google.genai import errors, types

from .config import (
    GEMINI_API_KEY,
    GEMINI_FALLBACK_MODEL,
    GEMINI_LOW_COST_MODEL,
    GEMINI_MODEL,
    GEMINI_SECONDARY_MODEL,
)
from .schemas import ChatTurnResponse, CropProfile, ScanResult, TranslationResponse

logger = logging.getLogger(__name__)
T = TypeVar("T")
TRANSIENT_STATUS_CODES = {408, 429, 500, 502, 503, 504, 529}
MODEL_UNAVAILABLE_STATUS_CODES = {404}
FALLBACK_STATUS_CODES = TRANSIENT_STATUS_CODES | MODEL_UNAVAILABLE_STATUS_CODES
LANGUAGE_NAMES = {
    "en": "English",
    "pcm": "Nigerian Pidgin English",
    "yo": "Yorùbá",
    "ha": "Hausa",
}


SYSTEM_PROMPT = """
You are CropIQ, an agricultural-only advisory assistant for Nigerian smallholder farmers.
Reply only about crops, crop symptoms, diagnosis, farm care, weather, and treatment safety.
Keep JSON keys in English and translate string values into the requested language.
Do not invent product dosages or spray intervals. For chemicals list active ingredients only.
Always include "follow the product label rate", PPE, and pre-harvest interval reminders.
Never claim certainty; label results as AI-generated advisory.
"""


@lru_cache(maxsize=2)
def _client(timeout_ms: int) -> genai.Client:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not configured")
    return genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(
            timeout=timeout_ms,
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )


def _generate(
    client: genai.Client,
    contents: str | list,
    config: types.GenerateContentConfig,
    response_validator: Callable[[str], T] | None = None,
):
    models = list(dict.fromkeys((
        GEMINI_MODEL,
        GEMINI_FALLBACK_MODEL,
        GEMINI_SECONDARY_MODEL,
        GEMINI_LOW_COST_MODEL,
    )))
    for index, model in enumerate(models):
        try:
            response = client.models.generate_content(
                model=model,
                contents=contents,
                config=config,
            )
            if response_validator is None:
                return response
            if not response.text or not response.text.strip():
                raise ValueError("Gemini returned an empty structured response")
            return response_validator(response.text)
        except httpx.TimeoutException:
            if index == len(models) - 1:
                raise
            logger.warning(
                "Gemini model %s timed out; trying the next configured model",
                model,
            )
        except errors.APIError as exc:
            if exc.code not in FALLBACK_STATUS_CODES or index == len(models) - 1:
                raise
            logger.warning(
                "Gemini model %s returned HTTP %s; trying the next configured model",
                model,
                exc.code,
            )
        except (json.JSONDecodeError, ValidationError, ValueError) as exc:
            if index == len(models) - 1:
                raise
            logger.warning(
                "Gemini model %s returned invalid structured output (%s); "
                "trying the next configured model",
                model,
                type(exc).__name__,
            )
    raise RuntimeError("No Gemini models are configured")


def _parse_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    return json.loads(text)


def _language_instruction(language: str) -> str:
    language_name = LANGUAGE_NAMES.get(language)
    if language_name is None:
        raise ValueError(f"Unsupported language: {language}")
    return (
        f"Write every user-facing natural-language string in {language_name}. "
        "Keep JSON keys and required enum values in English. Preserve crop names, "
        "scientific names, units, and active ingredient names."
    )


def chat(payload: dict, profile: CropProfile) -> ChatTurnResponse:
    prompt = json.dumps(payload, ensure_ascii=False)

    def validate_response(text: str) -> ChatTurnResponse:
        return ChatTurnResponse.model_validate({
            **_parse_json(text),
            "source": "live",
        })

    response = _generate(
        _client(15_000),  # Increased timeout to 15 seconds
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=f"{SYSTEM_PROMPT}\n{_language_instruction(profile.language)}",
            response_mime_type="application/json",
            response_schema=ChatTurnResponse,
            max_output_tokens=768,
            thinking_config=types.ThinkingConfig(thinking_level="LOW"),
            temperature=0.2,
        ),
        response_validator=validate_response,
    )
    return response


def scan(image_bytes: bytes, mime_type: str, profile: CropProfile) -> ScanResult:
    prompt = (
        f"Analyze this leaf image. Profile context: {profile.model_dump_json()}. "
        "Return only JSON with keys identified_issue, category, confidence, severity, "
        "visible_evidence, treatment(cultural, organic, chemical_active_ingredients, label_note), "
        "prevention, escalate, retake_hint. category must be one of fungal, bacterial, viral, "
        "pest, nutrient, abiotic, healthy, unclear. severity low/med/high. "
        "Set escalate true for high severity or low confidence. If unclear ask for a retake "
        "showing a single leaf, daylight, and full frame."
    )

    def validate_response(text: str) -> ScanResult:
        result = ScanResult.model_validate({
            **_parse_json(text),
            "source": "live",
        })
        treatment = result.treatment.model_copy(update={
            "label_note": result.treatment.label_note
            or "Follow the product label rate; use PPE and observe the pre-harvest interval"
        })
        return result.model_copy(update={
            "treatment": treatment,
            "escalate": result.severity == "high" or result.confidence == "low",
        })

    response = _generate(
        _client(25_000),  # Increased timeout to 25 seconds for image processing
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            prompt,
        ],
        config=types.GenerateContentConfig(
            system_instruction=f"{SYSTEM_PROMPT}\n{_language_instruction(profile.language)}",
            response_mime_type="application/json",
            response_schema=ScanResult,
            max_output_tokens=768,
            thinking_config=types.ThinkingConfig(thinking_level="LOW"),
            temperature=0.1,
        ),
        response_validator=validate_response,
    )
    return response


def translate_texts(texts: list[str], language: str) -> list[str]:
    language_name = LANGUAGE_NAMES.get(language)
    if language_name is None:
        raise ValueError(f"Unsupported language: {language}")

    def validate_response(text: str) -> list[str]:
        result = TranslationResponse.model_validate(_parse_json(text))
        if len(result.translations) != len(texts):
            raise ValueError("Gemini returned an incomplete translation")
        return result.translations

    response = _generate(
        _client(15_000),
        contents=json.dumps({
            "target_language": language_name,
            "texts": texts,
        }, ensure_ascii=False),
        config=types.GenerateContentConfig(
            system_instruction=(
                "You are a careful translator for CropIQ. Translate every input string "
                f"into {language_name}. Return one translation per input, in the same order. "
                "Preserve meaning and tone without adding explanations or advice. Keep names, "
                "crop names, scientific names, active ingredient names, units, and numbers unchanged."
            ),
            response_mime_type="application/json",
            response_schema=TranslationResponse,
            max_output_tokens=4096,
            temperature=0.1,
        ),
        response_validator=validate_response,
    )
    return response
