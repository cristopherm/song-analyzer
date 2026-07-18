from pathlib import Path

from app.api import analyze as analyze_route


def _auth_headers() -> dict[str, str]:
    return {"Authorization": "Bearer test-token"}


async def _download(_: str, __) -> Path:
    return Path("/tmp/input.wav")


async def test_analyze_returns_service_result(client, monkeypatch):
    monkeypatch.setattr(analyze_route, "download_audio", _download)
    monkeypatch.setattr(
        analyze_route,
        "analyze_audio",
        lambda _, **__: {
            "bpm": 120.0,
            "key": "C major",
            "duration_seconds": 10.0,
            "chords": [{"chord": "C major", "start_seconds": 0.0, "end_seconds": 10.0}],
        },
    )
    monkeypatch.setattr(analyze_route, "remove_file", lambda _: None)

    response = await client.post(
        "/analyze", headers=_auth_headers(), json={"audio_url": "https://example.com/song.wav"}
    )

    assert response.status_code == 200
    assert response.json() == {
        "bpm": 120.0,
        "key": "C major",
        "duration_seconds": 10.0,
        "chords": [{"chord": "C major", "start_seconds": 0.0, "end_seconds": 10.0}],
    }


async def test_analyze_rejects_invalid_json_payload(client):
    response = await client.post("/analyze", headers=_auth_headers(), json={"audio_url": ""})

    assert response.status_code == 422


async def test_analyze_accepts_youtube_url_through_shared_loader(client, monkeypatch):
    downloaded_urls: list[str] = []

    async def _youtube_download(url: str, _settings) -> Path:
        downloaded_urls.append(url)
        return Path("/tmp/input.wav")

    monkeypatch.setattr(analyze_route, "download_audio", _youtube_download)
    monkeypatch.setattr(
        analyze_route,
        "analyze_audio",
        lambda _, **__: {"bpm": 120.0, "key": "C major", "duration_seconds": 10.0, "chords": []},
    )
    monkeypatch.setattr(analyze_route, "remove_file", lambda _: None)

    response = await client.post(
        "/analyze",
        headers=_auth_headers(),
        json={"audio_url": "https://youtu.be/example"},
    )

    assert response.status_code == 200
    assert downloaded_urls == ["https://youtu.be/example"]


async def test_analyze_enables_chords_only_when_requested(client, monkeypatch):
    requested_options: list[bool] = []

    def _analyze(_, *, include_chords: bool):
        requested_options.append(include_chords)
        return {"bpm": 120.0, "key": "C major", "duration_seconds": 10.0, "chords": []}

    monkeypatch.setattr(analyze_route, "download_audio", _download)
    monkeypatch.setattr(analyze_route, "analyze_audio", _analyze)
    monkeypatch.setattr(analyze_route, "remove_file", lambda _: None)

    response = await client.post(
        "/analyze",
        headers=_auth_headers(),
        json={"audio_url": "https://example.com/song.wav", "include_chords": True},
    )

    assert response.status_code == 200
    assert requested_options == [True]


async def test_analyze_disables_chords_by_default(client, monkeypatch):
    requested_options: list[bool] = []

    def _analyze(_, *, include_chords: bool):
        requested_options.append(include_chords)
        return {"bpm": 120.0, "key": "C major", "duration_seconds": 10.0, "chords": []}

    monkeypatch.setattr(analyze_route, "download_audio", _download)
    monkeypatch.setattr(analyze_route, "analyze_audio", _analyze)
    monkeypatch.setattr(analyze_route, "remove_file", lambda _: None)

    response = await client.post(
        "/analyze",
        headers=_auth_headers(),
        json={"audio_url": "https://example.com/song.wav"},
    )

    assert response.status_code == 200
    assert requested_options == [False]
