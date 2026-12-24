import io

import numpy as np
import pytest
import soundfile as sf


class FakeEngine:
    """Stands in for the model. Returns a prediction chosen by the test, never touches the audio."""

    def __init__(self, transform=None, prob=0.95):
        self.transform = transform  # function(reference_phonetic) -> predicted phonetic
        self.prob = prob
        self.calls = 0

    def recognise(self, samples, script):
        self.calls += 1
        ref = script.phonemes
        pred = self.transform(ref) if self.transform else ref
        return pred, [self.prob] * len(pred)


def wav_bytes(seconds: float, seed: int = 0, amplitude: float = 0.3, sr: int = 16000) -> bytes:
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * sr)) / sr
    x = amplitude * np.sin(2 * np.pi * 220 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t))
    x = (x + 0.01 * rng.standard_normal(len(t))).astype(np.float32)
    buf = io.BytesIO()
    sf.write(buf, x, sr, format="WAV", subtype="PCM_16")
    return buf.getvalue()


@pytest.fixture
def fake_engine():
    return FakeEngine()
