import logging

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from google.genai import errors
import httpx

from .config import (
    AZURE_TRANSLATOR_KEY,
    AZURE_TRANSLATOR_REGION,
    CORS_ALLOWED_ORIGINS,
    GEMINI_API_KEY,
    GEMINI_FALLBACK_MODEL,
    GEMINI_LOW_COST_MODEL,
    GEMINI_MODEL,
    GEMINI_SECONDARY_MODEL,
)
from .gemini_service import (
    chat as gemini_chat,
    scan as gemini_scan,
)
from .translation_service import translate_texts
from .schemas import (
    ChatTurnRequest,
    ChatTurnResponse,
    CropProfile,
    ScanResult,
    TranslationRequest,
    TranslationResponse,
)
from .weather_service import forecast

app = FastAPI(title="CropIQ API", version="0.1.0")
logger = logging.getLogger(__name__)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(CORS_ALLOWED_ORIGINS),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _chat_failure_message(exc: Exception) -> str:
    if isinstance(exc, httpx.TimeoutException):
        return "Gemini took too long to respond. Please try again."
    if isinstance(exc, errors.APIError):
        if exc.code in {408, 429, 500, 502, 503, 504, 529}:
            return "Gemini is busy right now. Please try again shortly."
        if exc.code in {401, 403}:
            return "Gemini access failed. Check the server-side API key and permissions."
    if "GEMINI_API_KEY is not configured" in str(exc):
        return "Gemini API key is not configured on the server."
    return "Gemini could not complete this request. Please try again."


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "gemini_configured": bool(GEMINI_API_KEY),
        "primary_model": GEMINI_MODEL,
        "fallback_model": GEMINI_FALLBACK_MODEL,
        "secondary_model": GEMINI_SECONDARY_MODEL,
        "low_cost_model": GEMINI_LOW_COST_MODEL,
        "azure_translator_configured": bool(
            AZURE_TRANSLATOR_KEY and AZURE_TRANSLATOR_REGION
        ),
    }


@app.post("/api/translate", response_model=TranslationResponse)
def translate(request: TranslationRequest):
    try:
        translations = translate_texts(request.texts, request.language)
    except (httpx.HTTPError, errors.APIError, RuntimeError, ValueError) as exc:
        logger.warning("Text translation failed (%s)", type(exc).__name__)
        raise HTTPException(status_code=502, detail="Unable to translate generated text") from exc
    return TranslationResponse(translations=translations)


@app.post("/api/chat", response_model=ChatTurnResponse)
def chat(request: ChatTurnRequest):
    try:
        return gemini_chat(request.model_dump(), request.profile)
    except Exception as exc:
        logger.warning("Gemini chat failed (%s)", type(exc).__name__)
        profile = request.profile
        missing = [key for key in ("crop", "age", "growth_stage", "soil_type", "location", "symptoms")
                   if not getattr(profile, key)]
        next_question = f"What is the {missing[0].replace('_', ' ')}?" if missing else ""
        return ChatTurnResponse(
            reply=_chat_failure_message(exc),
            next_question=next_question,
            profile_patch={},
            source="unavailable",
        )


@app.post("/api/scan", response_model=ScanResult)
async def scan(
    image: UploadFile = File(...),
    profile: str = Form("{}"),
    language: str = Form("en"),
):
    import json
    try:
        profile_data = json.loads(profile)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid profile JSON")
    profile_data["language"] = language
    crop_profile = CropProfile.model_validate(profile_data)
    image_bytes = await image.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Image is empty")
    try:
        return gemini_scan(image_bytes, image.content_type or "image/jpeg", crop_profile)
    except Exception as exc:
        logger.warning("Gemini scan failed (%s)", type(exc).__name__)
        return ScanResult(
            identified_issue="Image analysis unavailable",
            category="unclear",
            confidence="low",
            severity="med",
            visible_evidence=["The live Gemini scan could not be completed"],
            prevention=["Retake a clear photo of one leaf in daylight"],
            escalate=True,
            retake_hint="Single leaf, daylight, fill the frame",
            source="unavailable",
        )


@app.get("/api/weather")
def get_weather(location: str | None = None, lat: float | None = None, lon: float | None = None):
    try:
        return forecast(location, lat, lon)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Weather service unavailable: {exc}")
