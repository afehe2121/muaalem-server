"""Response models (also shown in /docs and /openapi.json)."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

from . import texts

Status = Literal["checked_ok", "error", "unsure", "not_checked"]
ErrorType = Literal["substitution", "deletion", "insertion", "vowel", "madd", "tajweed"]


class WordResult(BaseModel):
    index: int = Field(description="0-based position of the word in the requested range")
    ayah: int
    text: str = Field(description="Tanzil Uthmani text of the word, unmodified")
    status: Status
    message: str
    findings_count: int


class Finding(BaseModel):
    word_index: int
    ayah: int
    word_text: str
    letter: str = Field(description="First Arabic letter at the spot")
    error_type: ErrorType
    expected: str
    spoken: str
    confidence: float = Field(description="DERIVED from the model's per-character probabilities. Not calibrated.")
    rule: Optional[str] = Field(default=None, description="Tajweed or Madd rule name (English), when relevant")


class AudioInfo(BaseModel):
    seconds: float
    quiet_warning: bool
    level_range_db: Optional[float]


class ModelInfo(BaseModel):
    id: str
    revision: str


class Summary(BaseModel):
    checked_ok: int
    error: int
    unsure: int
    not_checked: int


class SettingsUsed(BaseModel):
    madd_monfasel_len: int
    madd_mottasel_len: int
    madd_mottasel_waqf: int
    madd_aared_len: int


class CheckResponse(BaseModel):
    request_id: str
    surah: int
    from_ayah: int
    to_ayah: int
    reference_source: str = "Tanzil Quran Text (Uthmani), CC BY 3.0, via quran-transcript"
    settings_used: SettingsUsed
    model: ModelInfo
    audio: AudioInfo
    summary: Summary
    words: list[WordResult]
    findings: list[Finding]
    confidence_note: str = (
        "confidence is derived from the model's per-character probabilities at the spot of the "
        "difference. It is not a calibrated probability."
    )
    disclaimer_ar: str = texts.DISCLAIMER_AR
    disclaimer_en: str = texts.DISCLAIMER_EN
    ai_notice_ar: str = texts.AI_NOTICE_AR
    ai_notice_en: str = texts.AI_NOTICE_EN
    timing_ms: int


class HealthResponse(BaseModel):
    status: Literal["ok"]
    model_loaded: bool


class ErrorResponse(BaseModel):
    error: str
    message: str
    request_id: Optional[str] = None
