import logging

import httpx

from . import gemini_service
from .config import (
    AZURE_TRANSLATOR_ENDPOINT,
    AZURE_TRANSLATOR_KEY,
    AZURE_TRANSLATOR_REGION,
)

logger = logging.getLogger(__name__)
AZURE_MAX_REQUEST_CHARACTERS = 50_000
AZURE_TRANSLATABLE_LANGUAGES = {"en", "yo", "ha"}
TRANSIENT_AZURE_STATUS_CODES = {408, 429, 500, 502, 503, 504}


def _azure_translate_batch(texts: list[str], language: str) -> list[str]:
    response = httpx.post(
        f"{AZURE_TRANSLATOR_ENDPOINT}/translate",
        params={"api-version": "3.0", "to": language},
        headers={
            "Ocp-Apim-Subscription-Key": AZURE_TRANSLATOR_KEY,
            "Ocp-Apim-Subscription-Region": AZURE_TRANSLATOR_REGION,
        },
        json=[{"text": text} for text in texts],
        timeout=8.0,
    )
    response.raise_for_status()

    payload = response.json()
    if not isinstance(payload, list) or len(payload) != len(texts):
        raise ValueError("Azure Translator returned an incomplete translation")

    translations = []
    for item in payload:
        choices = item.get("translations") if isinstance(item, dict) else None
        text = choices[0].get("text") if choices and isinstance(choices[0], dict) else None
        if not isinstance(text, str):
            raise ValueError("Azure Translator returned an invalid translation")
        translations.append(text)
    return translations


def _azure_translate(texts: list[str], language: str) -> list[str]:
    translations = []
    batch = []
    batch_size = 0

    for text in texts:
        if len(text) > AZURE_MAX_REQUEST_CHARACTERS:
            raise ValueError("A text exceeds Azure Translator's request limit")
        if batch and batch_size + len(text) > AZURE_MAX_REQUEST_CHARACTERS:
            translations.extend(_azure_translate_batch(batch, language))
            batch = []
            batch_size = 0
        batch.append(text)
        batch_size += len(text)

    if batch:
        translations.extend(_azure_translate_batch(batch, language))
    return translations


def translate_texts(texts: list[str], language: str) -> list[str]:
    if language not in {"en", "pcm", "yo", "ha"}:
        raise ValueError(f"Unsupported language: {language}")

    azure_is_configured = AZURE_TRANSLATOR_KEY and AZURE_TRANSLATOR_REGION
    if not azure_is_configured or language not in AZURE_TRANSLATABLE_LANGUAGES:
        return gemini_service.translate_texts(texts, language)

    try:
        return _azure_translate(texts, language)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code not in TRANSIENT_AZURE_STATUS_CODES:
            logger.error(
                "Azure Translator returned non-transient HTTP %s",
                exc.response.status_code,
            )
            raise
        logger.warning(
            "Azure Translator returned transient HTTP %s; falling back to Gemini",
            exc.response.status_code,
        )
    except (httpx.RequestError, ValueError) as exc:
        logger.warning(
            "Azure Translator failed (%s); falling back to Gemini",
            type(exc).__name__,
        )

    return gemini_service.translate_texts(texts, language)
