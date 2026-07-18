from contextlib import asynccontextmanager
from types import SimpleNamespace

import pytest

from app.core.exceptions import DownloadTooLargeError, InvalidAudioURLError
from app.services import audio_loader


class _Response:
    def __init__(self, content_type: str, chunks: list[bytes], content_length: str | None = None):
        self.is_error = False
        self.status_code = 200
        self.headers = {"content-type": content_type}
        if content_length:
            self.headers["content-length"] = content_length
        self._chunks = chunks

    async def aiter_bytes(self):
        for chunk in self._chunks:
            yield chunk


class _Client:
    def __init__(self, response: _Response, **_):
        self.response = response

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        return False

    @asynccontextmanager
    async def stream(self, *_args, **_kwargs):
        yield self.response


def _settings(limit: int = 10) -> SimpleNamespace:
    return SimpleNamespace(audio_download_timeout_seconds=1, max_audio_size_bytes=limit)


async def test_download_rejects_non_audio_content_type(monkeypatch):
    monkeypatch.setattr(
        audio_loader.httpx, "AsyncClient", lambda **kwargs: _Client(_Response("text/html", [b"nope"]))
    )

    with pytest.raises(InvalidAudioURLError, match="Content-Type"):
        await audio_loader.download_audio("https://example.com/file", _settings())


async def test_download_enforces_streamed_size_limit(monkeypatch):
    monkeypatch.setattr(
        audio_loader.httpx,
        "AsyncClient",
        lambda **kwargs: _Client(_Response("audio/wav", [b"12345", b"67890", b"x"])),
    )

    with pytest.raises(DownloadTooLargeError):
        await audio_loader.download_audio("https://example.com/file.wav", _settings(limit=10))


async def test_download_writes_audio_bytes(monkeypatch):
    monkeypatch.setattr(
        audio_loader.httpx,
        "AsyncClient",
        lambda **kwargs: _Client(_Response("audio/wav; charset=binary", [b"RIFFdata"])),
    )

    path = await audio_loader.download_audio("https://example.com/file.wav", _settings())
    try:
        assert path.read_bytes() == b"RIFFdata"
    finally:
        path.unlink(missing_ok=True)
