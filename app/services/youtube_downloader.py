"""Bounded YouTube audio downloads using yt-dlp's Python API."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path
from tempfile import mkdtemp
from typing import Any

from app.core.config import Settings
from app.core.exceptions import DownloadTooLargeError, InvalidAudioURLError

try:  # Kept optional at import time so application diagnostics remain usable.
    from yt_dlp import YoutubeDL
except ImportError:  # pragma: no cover - installation is covered by project dependencies.
    YoutubeDL = None  # type: ignore[assignment,misc]

_TEMP_DIRECTORY_PREFIX = "song-analyzer-ytdlp-"
_LOGGER = logging.getLogger(__name__)


class _YtDlpLogger:
    """Send yt-dlp diagnostics to the application's server logs."""

    def debug(self, message: str) -> None:
        _LOGGER.debug("yt-dlp: %s", message)

    def warning(self, message: str) -> None:
        _LOGGER.warning("yt-dlp: %s", message)

    def error(self, message: str) -> None:
        _LOGGER.error("yt-dlp: %s", message)


def _reported_size(info: dict[str, Any]) -> int | None:
    """Return the largest selected stream size reported by yt-dlp, if any."""

    sizes: list[int] = []
    candidates = [info, *info.get("requested_formats", [])]
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        for key in ("filesize", "filesize_approx"):
            size = candidate.get(key)
            if isinstance(size, int) and size >= 0:
                sizes.append(size)
    return max(sizes, default=None)


def _download_options(output_template: Path, settings: Settings) -> dict[str, Any]:
    return {
        # Do not fall back to ``best``: it may be a muxed video+audio stream.
        "format": "bestaudio",
        "noplaylist": True,
        "outtmpl": str(output_template),
        "socket_timeout": settings.audio_download_timeout_seconds,
        "max_filesize": settings.max_audio_size_bytes,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "overwrites": True,
        "logger": _YtDlpLogger(),
        "postprocessors": [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}
        ],
    }


def _downloaded_audio_path(directory: Path) -> Path:
    files = [
        path
        for path in directory.glob("audio.*")
        if path.is_file() and not path.name.endswith((".part", ".ytdl"))
    ]
    mp3_files = [path for path in files if path.suffix.lower() == ".mp3"]
    if len(mp3_files) == 1:
        return mp3_files[0]
    if len(files) == 1:
        return files[0]
    raise InvalidAudioURLError("Could not obtain audio from YouTube")


def download_youtube_audio(audio_url: str, settings: Settings) -> Path:
    """Download one YouTube item's audio to a caller-owned temporary file.

    This function is synchronous because yt-dlp is synchronous. Call it from a
    worker thread when serving an async request.
    """

    if YoutubeDL is None:
        _LOGGER.error("yt-dlp is not installed; YouTube audio download is unavailable")
        raise InvalidAudioURLError("YouTube audio download is unavailable")
    if shutil.which("ffmpeg") is None:
        _LOGGER.error("ffmpeg is not available; yt-dlp cannot extract YouTube audio to MP3")
        raise InvalidAudioURLError("YouTube audio extraction requires ffmpeg on the server")

    directory = Path(mkdtemp(prefix=_TEMP_DIRECTORY_PREFIX))
    output_template = directory / "audio.%(ext)s"
    try:
        with YoutubeDL(_download_options(output_template, settings)) as downloader:
            info = downloader.extract_info(audio_url, download=False)
            if not isinstance(info, dict):
                raise InvalidAudioURLError("Could not obtain audio from YouTube")
            size = _reported_size(info)
            _LOGGER.warning(
                "yt-dlp selected audio stream: reported_size=%s bytes, limit=%s bytes, "
                "format_id=%s, audio_codec=%s, video_codec=%s",
                size,
                settings.max_audio_size_bytes,
                info.get("format_id"),
                info.get("acodec"),
                info.get("vcodec"),
            )
            if size is not None and size > settings.max_audio_size_bytes:
                raise DownloadTooLargeError("Audio download exceeds the configured size limit")
            downloader.extract_info(audio_url, download=True)

        path = _downloaded_audio_path(directory)
        final_size = path.stat().st_size
        _LOGGER.warning("yt-dlp extracted MP3: final_size=%s bytes", final_size)
        if final_size == 0:
            raise InvalidAudioURLError("Downloaded audio is empty")
        if final_size > settings.max_audio_size_bytes:
            raise DownloadTooLargeError("Audio download exceeds the configured size limit")
        return path
    except (InvalidAudioURLError, DownloadTooLargeError):
        shutil.rmtree(directory, ignore_errors=True)
        raise
    except Exception as exc:
        _LOGGER.exception("yt-dlp failed while obtaining audio from YouTube")
        shutil.rmtree(directory, ignore_errors=True)
        raise InvalidAudioURLError("Could not obtain audio from YouTube") from exc
