"""Settings. Everything can be changed with environment variables (MUAALEM_*)."""

from __future__ import annotations

import os
from dataclasses import dataclass

# Pinned model. Change only together with a re-test (see docs/RECORDING_PROTOCOL.md).
MODEL_ID = "obadx/muaalem-model-v3_2"
MODEL_REVISION = "5e1a7220bb4ff2f2db9072f4053cf2894c4255d3"
SAMPLE_RATE = 16000


def _int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    return int(raw) if raw not in (None, "") else default


def _float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    return float(raw) if raw not in (None, "") else default


def _bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw in (None, ""):
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _origins(name: str) -> tuple[str, ...]:
    raw = os.environ.get(name, "")
    return tuple(o.strip() for o in raw.split(",") if o.strip())


@dataclass(frozen=True)
class Settings:
    model_id: str = MODEL_ID
    model_revision: str = MODEL_REVISION
    threads: int = 2
    cors_origins: tuple[str, ...] = ()
    trust_proxy: bool = False
    max_upload_bytes: int = 8 * 1024 * 1024
    min_seconds: float = 0.5
    max_seconds: float = 20.0
    max_ayat: int = 10
    rate_per_minute: int = 30
    max_queue: int = 4
    ffmpeg_timeout_seconds: float = 20.0
    # Heuristic thresholds. Not calibrated yet; tune them on eval data only.
    error_confidence: float = 0.7
    unsure_mean_prob: float = 0.5
    quiet_range_db: float = 12.0
    madd_monfasel_len: int = 4
    madd_mottasel_len: int = 4
    madd_mottasel_waqf: int = 4
    madd_aared_len: int = 4


def load_settings() -> Settings:
    d = Settings()
    return Settings(
        threads=_int("MUAALEM_THREADS", d.threads),
        cors_origins=_origins("MUAALEM_CORS_ORIGINS"),
        trust_proxy=_bool("MUAALEM_TRUST_PROXY", d.trust_proxy),
        max_upload_bytes=_int("MUAALEM_MAX_UPLOAD_BYTES", d.max_upload_bytes),
        min_seconds=_float("MUAALEM_MIN_SECONDS", d.min_seconds),
        max_seconds=_float("MUAALEM_MAX_SECONDS", d.max_seconds),
        max_ayat=_int("MUAALEM_MAX_AYAT", d.max_ayat),
        rate_per_minute=_int("MUAALEM_RATE_PER_MINUTE", d.rate_per_minute),
        max_queue=_int("MUAALEM_MAX_QUEUE", d.max_queue),
        error_confidence=_float("MUAALEM_ERROR_CONFIDENCE", d.error_confidence),
        unsure_mean_prob=_float("MUAALEM_UNSURE_MEAN_PROB", d.unsure_mean_prob),
    )
