"""One real-model run. Skipped when the model is not in the local cache.

Optional: set MUAALEM_TEST_CLIP to a local recitation file (never committed) to also
check the response shape on real audio. No accuracy is asserted.
"""
import os

import pytest
from fastapi.testclient import TestClient

from app.config import MODEL_REVISION, Settings


def _model_cached() -> bool:
    try:
        from huggingface_hub import snapshot_download

        snapshot_download(repo_id=Settings().model_id, revision=MODEL_REVISION, local_files_only=True)
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _model_cached(), reason="model not in local cache")


def test_real_model_smoke(tmp_path):
    from app.main import create_app
    from tests.conftest import wav_bytes

    app = create_app(settings=Settings())
    clip = os.environ.get("MUAALEM_TEST_CLIP")
    if clip:
        with open(clip, "rb") as fh:
            audio = fh.read()
    else:
        audio = wav_bytes(4.0, seed=1)
    name = os.path.basename(clip) if clip else "tone.wav"
    with TestClient(app) as c:  # runs the lifespan: loads the model
        r = c.post("/v1/check", data={"surah": "1", "from_ayah": "2", "to_ayah": "2"},
                   files={"audio": (name, audio, "audio/wav")})
    assert r.status_code == 200, r.text
    body = r.json()
    assert sum(body["summary"].values()) == len(body["words"]) == 4
    assert {w["status"] for w in body["words"]} <= {"checked_ok", "error", "unsure", "not_checked"}
