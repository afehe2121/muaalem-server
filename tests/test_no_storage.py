import base64
import logging
import tempfile

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from tests.conftest import FakeEngine, wav_bytes


@pytest.fixture
def isolated_tmp(tmp_path, monkeypatch):
    """Point the temp dir and the working dir at an empty folder, so any file written
    there would be found."""
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _files(root):
    return sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())


def test_no_audio_file_is_left_on_disk(isolated_tmp):
    # Big enough to go past Starlette's 1 MB spool threshold, the case that would hit the disk.
    audio = wav_bytes(20.0, seed=3, sr=48000)
    assert len(audio) > 1024 * 1024
    c = TestClient(create_app(settings=Settings(), engine=FakeEngine()))
    before = _files(isolated_tmp)
    r = c.post("/v1/check", data={"surah": "1", "from_ayah": "2", "to_ayah": "3"},
               files={"audio": ("rec.wav", audio, "audio/wav")})
    assert r.status_code == 200, r.text
    assert _files(isolated_tmp) == before == []


def test_no_audio_bytes_in_logs_or_output(isolated_tmp, caplog, capsys):
    caplog.set_level(logging.DEBUG)
    audio = wav_bytes(3.0, seed=7)
    marker_raw = audio[2000:2064]  # a slice of the audio itself
    c = TestClient(create_app(settings=Settings(), engine=FakeEngine()))
    r = c.post("/v1/check", data={"surah": "1", "from_ayah": "2", "to_ayah": "3"},
               files={"audio": ("rec.wav", audio, "audio/wav")})
    assert r.status_code == 200
    captured = capsys.readouterr()
    text = "\n".join([rec.getMessage() for rec in caplog.records] + [captured.out, captured.err])
    for needle in (marker_raw.hex(), base64.b64encode(marker_raw).decode(), marker_raw[:16].hex()):
        assert needle not in text
    assert "rid=" in text  # the request log line exists, without content


def test_failed_decode_leaves_no_file_and_no_bytes_in_logs(isolated_tmp, caplog, capsys):
    caplog.set_level(logging.DEBUG)
    junk = b"RIFF" + b"\x00" * 4 + b"WAVE" + bytes(range(200))  # looks like WAV, is not
    c = TestClient(create_app(settings=Settings(), engine=FakeEngine()))
    r = c.post("/v1/check", data={"surah": "1", "from_ayah": "2", "to_ayah": "3"},
               files={"audio": ("bad.wav", junk, "audio/wav")})
    assert r.status_code == 422
    assert _files(isolated_tmp) == []
    text = "\n".join([rec.getMessage() for rec in caplog.records] + [capsys.readouterr().out])
    assert junk[12:40].hex() not in text
