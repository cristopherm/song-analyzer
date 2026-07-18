from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.exceptions import DownloadTooLargeError, InvalidAudioURLError
from app.services import audio_loader, youtube_downloader


def _settings(limit: int = 10) -> SimpleNamespace:
    return SimpleNamespace(audio_download_timeout_seconds=3, max_audio_size_bytes=limit)


class _YoutubeDL:
    options: dict
    info: dict = {"filesize": 8}

    def __init__(self, options):
        type(self).options = options

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def extract_info(self, _url, *, download):
        if download:
            output = Path(self.options["outtmpl"].replace("%(ext)s", "mp3"))
            output.write_bytes(b"MP3data")
        return self.info


def test_downloads_youtube_audio_with_bounded_single_item_options(monkeypatch):
    monkeypatch.setattr(youtube_downloader, "YoutubeDL", _YoutubeDL)
    monkeypatch.setattr(youtube_downloader.shutil, "which", lambda _: "/usr/bin/ffmpeg")

    path = youtube_downloader.download_youtube_audio("https://youtu.be/example", _settings())
    try:
        assert path.suffix == ".mp3"
        assert path.read_bytes() == b"MP3data"
        assert _YoutubeDL.options["format"] == "bestaudio"
        assert _YoutubeDL.options["noplaylist"] is True
        assert _YoutubeDL.options["max_filesize"] == 10
        assert _YoutubeDL.options["socket_timeout"] == 3
        assert _YoutubeDL.options["postprocessors"] == [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}
        ]
    finally:
        parent = path.parent
        audio_loader.remove_file(path)
        assert not parent.exists()


def test_rejects_youtube_audio_when_reported_size_is_too_large(monkeypatch):
    class _TooLargeYoutubeDL(_YoutubeDL):
        info = {"filesize": 11}

    monkeypatch.setattr(youtube_downloader, "YoutubeDL", _TooLargeYoutubeDL)
    monkeypatch.setattr(youtube_downloader.shutil, "which", lambda _: "/usr/bin/ffmpeg")

    with pytest.raises(DownloadTooLargeError):
        youtube_downloader.download_youtube_audio("https://youtu.be/example", _settings())


def test_hides_ytdlp_failure_details(monkeypatch):
    class _FailingYoutubeDL:
        def __init__(self, _options):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def extract_info(self, *_args, **_kwargs):
            raise RuntimeError("provider internal diagnostic")

    monkeypatch.setattr(youtube_downloader, "YoutubeDL", _FailingYoutubeDL)
    monkeypatch.setattr(youtube_downloader.shutil, "which", lambda _: "/usr/bin/ffmpeg")

    with pytest.raises(InvalidAudioURLError, match="Could not obtain audio from YouTube"):
        youtube_downloader.download_youtube_audio("https://youtu.be/example", _settings())


def test_explains_when_ffmpeg_is_not_installed(monkeypatch):
    monkeypatch.setattr(youtube_downloader, "YoutubeDL", _YoutubeDL)
    monkeypatch.setattr(youtube_downloader.shutil, "which", lambda _: None)

    with pytest.raises(InvalidAudioURLError, match="requires ffmpeg"):
        youtube_downloader.download_youtube_audio("https://youtu.be/example", _settings())
