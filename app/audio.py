"""Decode uploaded audio in memory. Nothing is written to disk.

WAV, FLAC and OGG go through soundfile. Everything else (MP3, M4A/MP4, WebM,
AAC) goes through an ffmpeg process that reads from stdin and writes raw PCM to
stdout, so no temporary file is created.
"""

from __future__ import annotations

import io
import shutil
import subprocess

import numpy as np

from .config import SAMPLE_RATE


class AudioError(Exception):
    def __init__(self, code: str, message: str, status: int = 422):
        super().__init__(code)
        self.code = code
        self.message = message
        self.status = status


def sniff_format(data: bytes) -> str | None:
    """Detect the container from its first bytes. The client's file name and type are ignored."""
    if len(data) < 12:
        return None
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "wav"
    if data[:4] == b"fLaC":
        return "flac"
    if data[:4] == b"OggS":
        return "ogg"
    if data[:3] == b"ID3" or (data[0] == 0xFF and (data[1] & 0xE0) == 0xE0):
        return "mp3"
    if data[4:8] == b"ftyp":
        return "mp4"
    if data[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    return None


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def decode_to_mono16k(data: bytes, fmt: str, max_seconds: float, timeout: float) -> np.ndarray:
    """Return mono float32 samples at 16 kHz. Raises AudioError on any decode problem."""
    if fmt in ("wav", "flac", "ogg"):
        return _decode_soundfile(data, max_seconds)
    return _decode_ffmpeg(data, max_seconds, timeout)


def _decode_soundfile(data: bytes, max_seconds: float) -> np.ndarray:
    import soundfile as sf
    from scipy.signal import resample_poly

    try:
        info = sf.info(io.BytesIO(data))
        if info.samplerate and info.frames / info.samplerate > max_seconds + 1:
            raise AudioError("audio_too_long", "التسجيل أطول من المسموح.")
        samples, sr = sf.read(io.BytesIO(data), dtype="float32", always_2d=True)
    except AudioError:
        raise
    except Exception:  # corrupt file; do not echo the library message
        raise AudioError("audio_decode_failed", "تعذر قراءة الملف الصوتي. جرّب ملفاً آخر.")
    mono = samples.mean(axis=1).astype(np.float32)
    return _resample(mono, sr, resample_poly)


def _resample(mono: np.ndarray, sr: int, resample_poly) -> np.ndarray:
    if sr == SAMPLE_RATE:
        return mono
    from math import gcd

    g = gcd(SAMPLE_RATE, sr)
    return resample_poly(mono, SAMPLE_RATE // g, sr // g).astype(np.float32)


def _decode_ffmpeg(data: bytes, max_seconds: float, timeout: float) -> np.ndarray:
    if not ffmpeg_available():
        raise AudioError("format_not_supported", "هذا النوع من الملفات غير مدعوم على هذا الخادم. ارفع WAV أو MP3 أو M4A.", 415)
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin",
        "-i", "pipe:0",
        "-vn", "-ac", "1", "-ar", str(SAMPLE_RATE),
        "-t", str(max_seconds + 1),
        "-f", "f32le", "pipe:1",
    ]
    try:
        proc = subprocess.run(cmd, input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        raise AudioError("audio_decode_failed", "تعذر قراءة الملف الصوتي في الوقت المحدد.")
    if proc.returncode != 0 or not proc.stdout:
        raise AudioError("audio_decode_failed", "تعذر قراءة الملف الصوتي. جرّب ملفاً آخر.")
    usable = len(proc.stdout) - (len(proc.stdout) % 4)
    return np.frombuffer(proc.stdout[:usable], dtype="<f4").astype(np.float32)
