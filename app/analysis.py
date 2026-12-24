"""Reference building, alignment, error mapping, confidence and word status.

Everything here is pure Python / numpy except the one call to the model in
`check_samples`. Phoneme comparison only: no speech-to-text, no text matching of the
recited words.

Confidence values are DERIVED from the model's per-character probabilities for the
spot where a difference was found. They are not a calibrated probability.
"""

from __future__ import annotations

import difflib
import functools
import re
import unicodedata
from dataclasses import dataclass, field

import numpy as np
from quran_transcript import Aya, MoshafAttributes, explain_error, quran_phonetizer

from . import texts
from .config import Settings

VOWEL_NAMES = {"fatha": "فتحة", "dama": "ضمة", "kasra": "كسرة", "skoon": "سكون"}


@functools.lru_cache(maxsize=4096)
def is_letter(ch: str) -> bool:
    try:
        return unicodedata.name(ch).startswith("ARABIC LETTER")
    except ValueError:
        return False


@dataclass
class RefWord:
    index: int
    ayah: int
    text: str
    start: int  # char span in the joined uthmani text
    end: int
    ph_start: int | None = None  # char span in the reference phonetic script
    ph_end: int | None = None


@dataclass
class Reference:
    surah: int
    from_ayah: int
    to_ayah: int
    uthmani: str
    script: object  # quran_transcript QuranPhoneticScriptOutput (phonemes, sifat, mappings)
    words: list[RefWord] = field(default_factory=list)

    @property
    def phonetic(self) -> str:
        return self.script.phonemes


def moshaf_for(settings: Settings, overrides: dict | None = None) -> MoshafAttributes:
    kw = dict(
        madd_monfasel_len=settings.madd_monfasel_len,
        madd_mottasel_len=settings.madd_mottasel_len,
        madd_mottasel_waqf=settings.madd_mottasel_waqf,
        madd_aared_len=settings.madd_aared_len,
    )
    kw.update(overrides or {})
    return MoshafAttributes(rewaya="hafs", **kw)


def build_reference(surah: int, from_ayah: int, to_ayah: int, moshaf: MoshafAttributes) -> Reference:
    """Tanzil / quran-transcript Uthmani text, used unchanged."""
    parts: list[tuple[int, str]] = []
    for a in range(from_ayah, to_ayah + 1):
        parts.append((a, Aya(surah, a).get().uthmani))
    joined = " ".join(text for _, text in parts)

    words: list[RefWord] = []
    offset = 0
    for ayah, text in parts:
        for m in re.finditer(r"\S+", text):
            token = m.group(0)
            if any(is_letter(ch) for ch in token):
                words.append(RefWord(len(words), ayah, token, offset + m.start(), offset + m.end()))
        offset += len(text) + 1

    script = quran_phonetizer(joined, moshaf, remove_spaces=True)
    uth_to_ph = script.mappings.uth_to_ph
    if len(uth_to_ph) != len(joined):
        raise RuntimeError("mapping length does not match text length")  # internal consistency check
    for w in words:
        lo, hi = None, None
        for i in range(w.start, w.end):
            mp = uth_to_ph[i]
            if mp.start < mp.end:
                lo = mp.start if lo is None else min(lo, mp.start)
                hi = mp.end if hi is None else max(hi, mp.end)
        w.ph_start, w.ph_end = lo, hi
    return Reference(surah, from_ayah, to_ayah, joined, script, words)


@dataclass
class Alignment:
    r2p: list  # for each reference char: index in predicted text, or None (not heard)
    last_covered: int  # last reference char index that was heard, -1 if none


MIN_ANCHOR = 3  # shortest equal run that counts as real evidence of a heard sound


def align(ref_text: str, pred_text: str) -> Alignment:
    sm = difflib.SequenceMatcher(None, ref_text, pred_text, autojunk=False)
    ops = sm.get_opcodes()
    # Short matches after the last long match are coincidences (for example two madd
    # marks), not evidence that the reference text further on was recited.
    def is_anchor(i1: int, i2: int) -> bool:
        # A real anchor is long enough and contains letters, not only vowel or madd marks.
        return i2 - i1 >= MIN_ANCHOR and sum(is_letter(c) for c in ref_text[i1:i2]) >= 2

    anchor = max((i2 for tag, i1, i2, _, _ in ops if tag == "equal" and is_anchor(i1, i2)), default=-1)
    r2p: list = [None] * len(ref_text)
    for tag, i1, i2, j1, j2 in ops:
        if tag == "equal":
            if not is_anchor(i1, i2) and i1 >= anchor:
                continue
            for k in range(i2 - i1):
                r2p[i1 + k] = j1 + k
        elif tag == "replace" and j2 > j1:
            # Only a block that lies before the last solid match is treated as heard. A block
            # after it is the end of the recording, where a long reference span is usually
            # unrecited words, so it is not mapped (a missed end-of-recording substitution
            # becomes "unsure" or "not_checked", never a false error).
            if i2 > anchor or (i2 - i1) > (j2 - j1) + 3:
                continue
            for k in range(min(i2 - i1, j2 - j1)):
                r2p[i1 + k] = j1 + k
    last = max((i for i, v in enumerate(r2p) if v is not None), default=-1)
    return Alignment(r2p, last)


def classify(e) -> tuple[str, list[str]]:
    """Map a quran_transcript ReciterError to our error_type plus the rule names involved."""
    names: list[str] = []
    for attr in ("ref_tajweed_rules", "inserted_tajweed_rules", "replaced_tajweed_rules", "missing_tajweed_rules"):
        for r in getattr(e, attr, None) or []:
            name = getattr(r, "name", None)
            en = getattr(name, "en", None) or str(name or "")
            if en:
                names.append(en)
    if e.error_type == "tashkeel":
        return "vowel", names
    if e.error_type == "tajweed":
        is_madd = any("madd" in n.lower() or "mad alif" in n.lower() for n in names)
        return ("madd" if is_madd else "tajweed"), names
    return {"replace": "substitution", "delete": "deletion", "insert": "insertion"}.get(
        e.speech_error_type, "substitution"
    ), names


def _word_at(words: list[RefWord], pos: int) -> RefWord:
    for w in words:
        if w.start <= pos < w.end:
            return w
    for w in words:
        if w.start >= pos:
            return w
    return words[-1]


def _first_letter(text: str) -> str | None:
    for ch in text:
        if is_letter(ch):
            return ch
    return None


def _spoken_span(pred: str, spoken: str, estimate: int) -> tuple[int, int] | None:
    if not spoken:
        return None
    starts, k = [], 0
    while True:
        k = pred.find(spoken, k)
        if k < 0:
            break
        starts.append(k)
        k += 1
    if not starts:
        return None
    best = min(starts, key=lambda s: abs(s - estimate))
    return best, best + len(spoken)


def map_findings(ref: Reference, pred: str, probs: list[float], ali: Alignment, errors: list) -> list[dict]:
    findings: list[dict] = []
    n = len(probs)
    for e in errors:
        rs, _re = e.ph_pos
        if rs > ali.last_covered:
            continue  # after the last heard sound: not checked, so no claim is made
        est = next((ali.r2p[i] for i in range(max(rs, 0), len(ali.r2p)) if ali.r2p[i] is not None), len(pred))
        spoken = e.preditected_ph or ""
        span = _spoken_span(pred, spoken, est)
        if span and span[1] <= n:
            vals = probs[span[0]:span[1]]
        else:
            vals = [probs[i] for i in (est - 1, est) if 0 <= i < n]
        confidence = float(np.mean(vals)) if vals else 0.0

        etype, rules = classify(e)
        s, t = e.uthmani_pos
        word = _word_at(ref.words, s)
        letter = _first_letter(ref.uthmani[s:t]) or _first_letter(word.text) or ""
        if etype == "vowel":
            expected = VOWEL_NAMES.get(getattr(e, "expected_tashkeel", None) or "", "بدون حركة")
            spoken_label = VOWEL_NAMES.get(getattr(e, "predicted_tashkeel", None) or "", "بدون حركة")
        else:
            expected = e.expected_ph or ""
            spoken_label = spoken
        item = {
            "word_index": word.index,
            "ayah": word.ayah,
            "word_text": word.text,
            "letter": letter,
            "error_type": etype,
            "expected": expected,
            "spoken": spoken_label,
            "confidence": round(confidence, 2),
        }
        if etype in ("madd", "tajweed") and rules:
            item["rule"] = rules[0]
        findings.append(item)
    return findings


def word_statuses(ref: Reference, ali: Alignment, probs: list[float], findings: list[dict],
                  settings: Settings, quiet: bool) -> list[dict]:
    out = []
    # The reader usually pauses at the end of an ayah, but the reference joins ayat, so the
    # madd at the end of a middle ayah can be read longer than the reference. Such madd
    # findings are shown as "unsure" (re-read), not as errors, until per-ayah pauses are added.
    last_word = len(ref.words) - 1
    ayah_end = {w.index for w in ref.words if w.index != last_word and ref.words[w.index + 1].ayah != w.ayah}
    for w in ref.words:
        ws, we = w.ph_start, w.ph_end
        fs = [f for f in findings if f["word_index"] == w.index]
        base = {"index": w.index, "ayah": w.ayah, "text": w.text, "findings_count": len(fs)}
        if ws is None or we is None or we <= ws or ws > ali.last_covered:
            status = "not_checked"
        else:
            rng = range(ws, we)
            uncovered_inside = any(ali.r2p[i] is None for i in rng if i <= ali.last_covered)
            hard = [f for f in fs if not (f["error_type"] == "madd" and w.index in ayah_end)]
            if any(f["confidence"] >= settings.error_confidence for f in hard):
                status = "error"
            elif fs or uncovered_inside or we - 1 > ali.last_covered:
                status = "unsure"
            else:
                vals = [probs[ali.r2p[i]] for i in rng if ali.r2p[i] is not None and ali.r2p[i] < len(probs)]
                if not vals or float(np.mean(vals)) < settings.unsure_mean_prob or quiet:
                    status = "unsure"
                else:
                    status = "checked_ok"
        msg = {
            "checked_ok": texts.MSG_CHECKED_OK,
            "error": texts.MSG_ERROR,
            "unsure": texts.MSG_UNSURE,
            "not_checked": texts.MSG_NOT_CHECKED,
        }[status]
        base.update(status=status, message=msg)
        out.append(base)
    return out


def audio_quality(samples: np.ndarray, sample_rate: int, quiet_range_db: float) -> dict:
    """Level range between quiet and loud frames. A very flat level suggests noise or a far mic."""
    frame = int(0.025 * sample_rate)
    count = len(samples) // frame
    if count < 8:
        return {"level_range_db": None, "quiet": True}
    frames = samples[: count * frame].reshape(count, frame)
    rms = np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1))
    db = 20 * np.log10(np.maximum(rms, 1e-6))
    rng = float(np.percentile(db, 95) - np.percentile(db, 5))
    return {"level_range_db": round(rng, 1), "quiet": rng < quiet_range_db}


def analyse(ref: Reference, pred: str, probs: list[float], settings: Settings, quiet: bool) -> dict:
    ali = align(ref.phonetic, pred)
    errors = explain_error(
        uthmani_text=ref.uthmani,
        ref_ph_text=ref.phonetic,
        predicted_ph_text=pred,
        mappings=ref.script.mappings,
    )
    findings = map_findings(ref, pred, probs, ali, errors)
    words = word_statuses(ref, ali, probs, findings, settings, quiet)
    return {"words": words, "findings": findings}


def check_samples(samples: np.ndarray, reference: Reference, engine, settings: Settings,
                  sample_rate: int = 16000) -> dict:
    """Full check for decoded mono 16 kHz samples. Returns plain data (no audio, no phoneme text)."""
    quality = audio_quality(samples, sample_rate, settings.quiet_range_db)
    quiet = bool(quality["quiet"])
    pred, probs = engine.recognise(samples, reference.script)
    result = analyse(reference, pred, probs, settings, quiet)
    result["audio"] = {"seconds": round(len(samples) / sample_rate, 2), "quiet_warning": quiet,
                       "level_range_db": quality["level_range_db"]}
    return result
