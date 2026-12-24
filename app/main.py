"""FastAPI app: POST /v1/check, GET /health, GET /v1/about.

Audio is decoded in memory and never written to disk or to logs. Logs carry only
request id, route, status, sizes and timings.
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import __version__, texts
from .analysis import build_reference, check_samples, moshaf_for
from .audio import AudioError, decode_to_mono16k, sniff_format
from .config import MODEL_ID, MODEL_REVISION, SAMPLE_RATE, Settings, load_settings
from .guards import BodySizeLimit, RateLimiter, keep_multipart_in_memory
from .schemas import CheckResponse, ErrorResponse, HealthResponse

log = logging.getLogger("muaalem.api")


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(code)
        self.status, self.code, self.message = status, code, message


def create_app(settings: Optional[Settings] = None, engine=None) -> FastAPI:
    """`engine=None` loads the real model at startup. Tests pass a fake engine."""
    settings = settings or load_settings()
    keep_multipart_in_memory(settings.max_upload_bytes)
    state = {"engine": engine, "inflight": 0}
    limiter = RateLimiter(settings.rate_per_minute)
    gate = asyncio.Semaphore(1)  # one inference at a time on the CPU

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if state["engine"] is None:
            from .engine import MuaalemEngine

            state["engine"] = await asyncio.to_thread(MuaalemEngine, settings)
            log.info("model ready")
        yield

    app = FastAPI(
        title="Local Quran recitation checker (Hafs)",
        version=__version__,
        description=(
            "Phonetic comparison of a recitation against the Hafs reference. "
            "An aid for the teacher only. Not a religious ruling."
        ),
        lifespan=lifespan,
    )
    app.add_middleware(BodySizeLimit, max_bytes=settings.max_upload_bytes)
    if settings.cors_origins:
        app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins),
                           allow_methods=["GET", "POST"], allow_headers=["*"])

    @app.exception_handler(AppError)
    async def _app_error(request: Request, exc: AppError):
        return JSONResponse(status_code=exc.status,
                            content={"error": exc.code, "message": exc.message,
                                     "request_id": getattr(request.state, "request_id", None)})

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError):
        fields = [".".join(str(p) for p in err.get("loc", []) if p != "body") for err in exc.errors()]
        return JSONResponse(status_code=422, content={
            "error": "invalid_request",
            "message": "بعض البيانات غير صحيحة: " + ", ".join(f for f in fields if f),
        })

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception):
        # Log the exception type only: messages can carry input data.
        log.error("unhandled error type=%s", type(exc).__name__)
        return JSONResponse(status_code=500, content={
            "error": "internal_error", "message": "حدث خطأ داخلي. أعد المحاولة."})

    @app.middleware("http")
    async def _request_id(request: Request, call_next):
        request.state.request_id = uuid.uuid4().hex[:12]
        started = time.perf_counter()
        response = await call_next(request)
        if request.url.path == "/v1/check":
            log.info("rid=%s route=check status=%s ms=%d", request.state.request_id,
                     response.status_code, int((time.perf_counter() - started) * 1000))
        return response

    @app.get("/health", response_model=HealthResponse, tags=["meta"])
    async def health():
        return {"status": "ok", "model_loaded": state["engine"] is not None}

    @app.get("/v1/about", tags=["meta"])
    async def about():
        return {
            "name": "Local Quran recitation checker (Hafs)",
            "version": __version__,
            "model": {
                "id": MODEL_ID,
                "revision": MODEL_REVISION,
                "licence": "QML-1.0 (LICENSE file in the model repo; the model card metadata says 'other'). See NOTICE.md",
                "source": "https://huggingface.co/obadx/muaalem-model-v3_2",
            },
            "libraries": {
                "quran_muaalem": "0.4.6, QML-1.0 (see NOTICE.md)",
                "quran_transcript": "0.11.0, MIT",
            },
            "quran_text": {
                "source": "Tanzil Quran Text (Uthmani), via quran-transcript",
                "licence": "Creative Commons Attribution 3.0 (CC BY 3.0)",
                "copyright": "Tanzil Project",
                "modified": False,
                "notice": "Quran text: Tanzil Project, CC BY 3.0. Text is used unchanged.",
            },
            "method": (
                "The recitation is turned into the same phonetic script as the reference and "
                "the two are compared. No speech-to-text and no word matching."
            ),
            "disclaimer_ar": texts.DISCLAIMER_AR,
            "disclaimer_en": texts.DISCLAIMER_EN,
            "ai_notice_ar": texts.AI_NOTICE_AR,
            "ai_notice_en": texts.AI_NOTICE_EN,
            "data_handling": (
                "Audio is decoded in memory and is never stored, logged or sent anywhere. "
                "Only the result is returned."
            ),
            "accuracy": (
                "Not measured yet. No accuracy figures are published for this build. "
                "Tajweed checks are experimental and their accuracy is unknown."
            ),
            "limits": {
                "max_upload_bytes": settings.max_upload_bytes,
                "audio_seconds": [settings.min_seconds, settings.max_seconds],
                "max_ayat_per_request": settings.max_ayat,
                "rate_per_minute": settings.rate_per_minute,
                "formats": ["wav", "flac", "ogg", "mp3", "m4a/mp4", "webm", "aac"],
                "sample_rate_hz": SAMPLE_RATE,
            },
            "word_status": ["checked_ok", "error", "unsure", "not_checked"],
            "not_tested": ["tablet devices", "real student recordings (none collected yet)"],
        }

    @app.post("/v1/check", response_model=CheckResponse,
              responses={400: {"model": ErrorResponse}, 413: {"model": ErrorResponse},
                         415: {"model": ErrorResponse}, 422: {"model": ErrorResponse},
                         429: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
              tags=["check"])
    async def check(
        request: Request,
        audio: UploadFile = File(..., description="Recording. WAV, FLAC, OGG, MP3, M4A, WebM or AAC."),
        surah: int = Form(..., ge=1, le=114),
        from_ayah: int = Form(..., ge=1),
        to_ayah: int = Form(..., ge=1),
        madd_monfasel_len: int = Form(4),
        madd_mottasel_len: int = Form(4),
        madd_mottasel_waqf: int = Form(4),
        madd_aared_len: int = Form(4),
    ):
        started = time.perf_counter()
        client = request.client.host if request.client else "unknown"
        if settings.trust_proxy and request.headers.get("x-forwarded-for"):
            client = request.headers["x-forwarded-for"].split(",")[0].strip()
        if not limiter.allow(client):
            raise AppError(429, "rate_limited", "طلبات كثيرة في وقت قصير. انتظر دقيقة ثم أعد المحاولة.")
        allowed = {"madd_monfasel_len": (2, 3, 4, 5), "madd_mottasel_len": (4, 5, 6),
                   "madd_mottasel_waqf": (4, 5, 6), "madd_aared_len": (2, 4, 6)}
        chosen = {"madd_monfasel_len": madd_monfasel_len, "madd_mottasel_len": madd_mottasel_len,
                  "madd_mottasel_waqf": madd_mottasel_waqf, "madd_aared_len": madd_aared_len}
        if any(chosen[k] not in v for k, v in allowed.items()):
            raise AppError(422, "invalid_request", "قيمة إعداد المدود غير مسموحة.")
        if from_ayah > to_ayah:
            raise AppError(422, "invalid_range", "رقم الآية الأولى أكبر من الأخيرة.")
        if to_ayah - from_ayah + 1 > settings.max_ayat:
            raise AppError(422, "range_too_long", f"الحد الأقصى {settings.max_ayat} آيات في الطلب الواحد.")

        data = await audio.read(settings.max_upload_bytes + 1)
        if len(data) > settings.max_upload_bytes:
            raise AppError(413, "file_too_large", "الملف أكبر من الحد المسموح.")
        fmt = sniff_format(data)
        if fmt is None:
            raise AppError(415, "format_not_supported", "نوع الملف غير مدعوم. ارفع WAV أو MP3 أو M4A.")

        moshaf_opts = dict(madd_monfasel_len=madd_monfasel_len, madd_mottasel_len=madd_mottasel_len,
                           madd_mottasel_waqf=madd_mottasel_waqf, madd_aared_len=madd_aared_len)
        try:
            reference = await asyncio.to_thread(build_reference, surah, from_ayah, to_ayah,
                                                moshaf_for(settings, moshaf_opts))
        except Exception:
            raise AppError(422, "invalid_ayah", "الآية أو السورة المطلوبة غير موجودة.")

        try:
            samples = await asyncio.to_thread(decode_to_mono16k, data, fmt,
                                              settings.max_seconds, settings.ffmpeg_timeout_seconds)
        except AudioError as exc:
            raise AppError(exc.status, exc.code, exc.message)
        finally:
            del data  # drop the upload bytes as soon as they are decoded

        seconds = len(samples) / SAMPLE_RATE
        if seconds < settings.min_seconds:
            raise AppError(422, "audio_too_short", "التسجيل قصير جداً. سجّل الآيات كاملة.")
        if seconds > settings.max_seconds:
            raise AppError(422, "audio_too_long", f"التسجيل أطول من {int(settings.max_seconds)} ثانية.")

        if state["inflight"] >= settings.max_queue:
            raise AppError(503, "busy", "الخادم مشغول الآن. أعد المحاولة بعد قليل.")
        state["inflight"] += 1
        try:
            async with gate:
                result = await asyncio.to_thread(check_samples, samples, reference, state["engine"], settings)
        finally:
            state["inflight"] -= 1
            del samples

        words = result["words"]
        summary = {k: sum(1 for w in words if w["status"] == k)
                   for k in ("checked_ok", "error", "unsure", "not_checked")}
        return {
            "request_id": request.state.request_id,
            "surah": surah,
            "from_ayah": from_ayah,
            "to_ayah": to_ayah,
            "settings_used": moshaf_opts,
            "model": {"id": settings.model_id, "revision": settings.model_revision},
            "audio": result["audio"],
            "summary": summary,
            "words": words,
            "findings": result["findings"],
            "timing_ms": int((time.perf_counter() - started) * 1000),
        }

    return app
