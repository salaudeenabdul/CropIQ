from typing import Literal
from pydantic import BaseModel, Field


class CropProfile(BaseModel):
    crop: str = ""
    variety: str = ""
    age: str = ""
    growth_stage: str = ""
    soil_type: str = ""
    irrigation: str = ""
    location: str = ""
    symptoms: str = ""
    language: Literal["en", "pcm", "yo", "ha"] = "en"
    missing_fields: list[str] = Field(default_factory=list)


class ProfilePatch(BaseModel):
    crop: str | None = None
    variety: str | None = None
    age: str | None = None
    growth_stage: str | None = None
    soil_type: str | None = None
    irrigation: str | None = None
    location: str | None = None
    symptoms: str | None = None


class HealthBreakdown(BaseModel):
    symptom_severity: int = 0
    stage_care: int = 0
    weather_risk: int = 0


class HealthScore(BaseModel):
    score: int = Field(ge=0, le=100)
    label: str = "AI Estimate"
    assessment: str = ""
    breakdown: HealthBreakdown = Field(default_factory=HealthBreakdown)
    prioritized_actions: list[str] = Field(default_factory=list)
    risk_warnings: list[str] = Field(default_factory=list)
    rubric: str = "Symptom severity, stage-appropriate care, and weather risk"


class ChatTurnRequest(BaseModel):
    message: str
    profile: CropProfile = Field(default_factory=CropProfile)
    history: list[dict[str, str]] = Field(default_factory=list)


class TranslationRequest(BaseModel):
    language: Literal["en", "pcm", "yo", "ha"]
    texts: list[str] = Field(min_length=1, max_length=80)


class TranslationResponse(BaseModel):
    translations: list[str] = Field(min_length=1, max_length=80)


class ChatTurnResponse(BaseModel):
    reply: str
    profile_patch: ProfilePatch = Field(default_factory=ProfilePatch)
    next_question: str = ""
    ui_action: Literal[
        "none", "open_scanner", "show_weather", "share",
        "request_photo", "show_score_card", "show_weather_plan",
    ] = "none"
    health_score: HealthScore | None = None
    source: Literal["live", "cached", "unavailable"] = "live"
    health_advisory: HealthScore | None = None


class Treatment(BaseModel):
    cultural: list[str] = Field(default_factory=list)
    organic: list[str] = Field(default_factory=list)
    chemical_active_ingredients: list[str] = Field(default_factory=list)
    label_note: str = "Follow the product label rate"


class ScanResult(BaseModel):
    identified_issue: str
    category: Literal["fungal", "bacterial", "viral", "pest", "nutrient", "abiotic", "healthy", "unclear"]
    confidence: Literal["low", "medium", "high"]
    severity: Literal["low", "med", "high"]
    visible_evidence: list[str] = Field(default_factory=list)
    treatment: Treatment = Field(default_factory=Treatment)
    prevention: list[str] = Field(default_factory=list)
    escalate: bool = False
    retake_hint: str = ""
    source: Literal["live", "cached", "unavailable"] = "live"
    escalate_reason: str | None = None

