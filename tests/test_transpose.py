from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from app.api import transpose as transpose_route
from app.services.transform import transpose_audio


def _auth_headers() -> dict[str, str]:
    return {"Authorization": "Bearer test-token"}


async def _download(_: str, __) -> Path:
    return Path("/tmp/input.wav")


async def test_transpose_returns_mp3_response(client, monkeypatch, tmp_path):
    output = tmp_path / "result.wav"
    encoded = tmp_path / "result.mp3"
    sf.write(output, np.zeros(100, dtype=np.float32), 8_000)
    encoded.write_bytes(b"ID3mp3data")
    monkeypatch.setattr(transpose_route, "download_audio", _download)
    monkeypatch.setattr(transpose_route, "transpose_audio", lambda *_: output)
    monkeypatch.setattr(transpose_route, "encode_mp3", lambda _: encoded)
    monkeypatch.setattr(transpose_route, "remove_file", lambda _: None)

    response = await client.post(
        "/transpose",
        headers=_auth_headers(),
        json={"audio_url": "https://example.com/song.wav", "semitones": 2},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("audio/mpeg")
    assert "transposed.mp3" in response.headers["content-disposition"]
    assert response.content.startswith(b"ID3")


async def test_transpose_rejects_out_of_range_semitones(client):
    response = await client.post(
        "/transpose",
        headers=_auth_headers(),
        json={"audio_url": "https://example.com/song.wav", "semitones": 25},
    )

    assert response.status_code == 422


async def test_transpose_accepts_youtube_url_through_shared_loader(client, monkeypatch, tmp_path):
    output = tmp_path / "result.wav"
    encoded = tmp_path / "result.mp3"
    sf.write(output, np.zeros(100, dtype=np.float32), 8_000)
    encoded.write_bytes(b"ID3mp3data")
    downloaded_urls: list[str] = []

    async def _youtube_download(url: str, _settings) -> Path:
        downloaded_urls.append(url)
        return Path("/tmp/input.wav")

    monkeypatch.setattr(transpose_route, "download_audio", _youtube_download)
    monkeypatch.setattr(transpose_route, "transpose_audio", lambda *_: output)
    monkeypatch.setattr(transpose_route, "encode_mp3", lambda _: encoded)
    monkeypatch.setattr(transpose_route, "remove_file", lambda _: None)

    response = await client.post(
        "/transpose",
        headers=_auth_headers(),
        json={"audio_url": "https://www.youtube.com/watch?v=example", "semitones": 2},
    )

    assert response.status_code == 200
    assert downloaded_urls == ["https://www.youtube.com/watch?v=example"]


def test_pitch_shift_changes_dominant_frequency(tmp_path):
    sample_rate = 22_050
    seconds = 1.5
    time = np.arange(int(sample_rate * seconds)) / sample_rate
    source = tmp_path / "tone.wav"
    sf.write(source, (0.4 * np.sin(2 * np.pi * 440 * time)).astype(np.float32), sample_rate)

    result = transpose_audio(source, 4)
    try:
        samples, result_rate = sf.read(result)
        spectrum = np.abs(np.fft.rfft(samples))
        frequency = np.fft.rfftfreq(len(samples), d=1 / result_rate)[np.argmax(spectrum)]
        assert len(samples) == pytest.approx(len(time), rel=0.02)
        assert frequency == pytest.approx(440 * 2 ** (4 / 12), abs=8)
    finally:
        result.unlink(missing_ok=True)
