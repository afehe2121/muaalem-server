import io

import soundfile as sf
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from tests.conftest import FakeEngine, wav_bytes

DISCLAIMER_WORD = "الحكم النهائي"


def client(engine=None, raise_server_exceptions=True, **overrides):
    settings = Settings(**overrides)
    return TestClient(create_app(settings=settings, engine=engine or FakeEngine()),
                      raise_server_exceptions=raise_server_exceptions)


def post(c, data=None, audio=None, filename="a.wav", mime="audio/wav", **fields):
    form = {"surah": "1", "from_ayah": "2", "to_ayah": "3"}
    form.update(fields)
    files = {"audio": (filename, audio if audio is not None else wav_bytes(3.0), mime)} if data is None else {"audio": (filename, data, mime)}
    return c.post("/v1/check", data=form, files=files)


def test_health_and_about():
    c = client()
    assert c.get("/health").json() == {"status": "ok", "model_loaded": True}
    about = c.get("/v1/about").json()
    assert "CC BY 3.0" in about["quran_text"]["licence"]
    assert about["quran_text"]["modified"] is False
    assert DISCLAIMER_WORD in about["disclaimer_ar"]
    assert "not a religious ruling" in about["disclaimer_en"]
    assert "Not measured" in about["accuracy"]
    assert len(about["model"]["revision"]) == 40


def test_check_happy_path_shape():
    r = post(client())
    assert r.status_code == 200, r.text
    body = r.json()
    assert sum(body["summary"].values()) == len(body["words"]) == 6
    assert body["findings"] == []
    assert DISCLAIMER_WORD in body["disclaimer_ar"]
    assert body["model"]["revision"] == Settings().model_revision
    assert body["settings_used"]["madd_aared_len"] == 4


def test_check_reports_madd_setting_used():
    body = post(client(), madd_aared_len="2").json()
    assert body["settings_used"]["madd_aared_len"] == 2


def test_unsupported_format_is_415():
    r = post(client(), data=b"this is plain text, not audio at all", filename="a.wav")
    assert r.status_code == 415
    assert r.json()["error"] == "format_not_supported"


def test_too_short_audio_is_422():
    r = post(client(), audio=wav_bytes(0.2))
    assert r.status_code == 422
    assert r.json()["error"] == "audio_too_short"


def test_too_long_audio_is_422():
    r = post(client(max_seconds=20.0), audio=wav_bytes(25.0))
    assert r.status_code == 422
    assert r.json()["error"] == "audio_too_long"


def test_oversize_upload_is_413():
    c = client(max_upload_bytes=50_000)
    r = post(c, audio=wav_bytes(3.0))
    assert r.status_code == 413
    assert r.json()["error"] == "file_too_large"


def test_bad_ayah_is_422_with_plain_message():
    r = post(client(), surah="1", from_ayah="5", to_ayah="9")
    assert r.status_code == 422
    assert r.json()["error"] == "invalid_ayah"
    assert "Traceback" not in r.text


def test_reversed_or_long_range_is_422():
    assert post(client(), from_ayah="3", to_ayah="2").json()["error"] == "invalid_range"
    assert post(client(max_ayat=2), from_ayah="1", to_ayah="5").json()["error"] == "range_too_long"


def test_madd_options_are_checked_by_the_server():
    r = post(client(), madd_aared_len="3")
    assert r.status_code == 422
    assert r.json()["error"] == "invalid_request"


def test_rate_limit_returns_429():
    c = client(rate_per_minute=2)
    assert post(c).status_code == 200
    assert post(c).status_code == 200
    assert post(c).status_code == 429


def test_cors_only_for_configured_origin():
    c = client(cors_origins=("https://ok.example",))
    ok = c.options("/v1/check", headers={"Origin": "https://ok.example",
                                         "Access-Control-Request-Method": "POST"})
    assert ok.headers.get("access-control-allow-origin") == "https://ok.example"
    other = c.options("/v1/check", headers={"Origin": "https://evil.example",
                                            "Access-Control-Request-Method": "POST"})
    assert other.headers.get("access-control-allow-origin") is None


def test_openapi_is_generated():
    spec = client().get("/openapi.json").json()
    assert "/v1/check" in spec["paths"]
    assert "/health" in spec["paths"]
    assert "/v1/about" in spec["paths"]


def test_engine_error_returns_generic_500():
    class Broken(FakeEngine):
        def recognise(self, samples, script):
            raise RuntimeError("secret internal detail")

    r = post(client(engine=Broken(), raise_server_exceptions=False))
    assert r.status_code == 500
    assert "secret" not in r.text
    assert r.json()["error"] == "internal_error"
