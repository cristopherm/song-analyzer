"""Safe, bounded download of remote audio into a temporary file."""

import asyncio
import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlparse

import httpx

from app.core.config import Settings
from app.core.exceptions import DownloadTooLargeError, InvalidAudioURLError
from app.services.youtube_downloader import download_youtube_audio


def _validate_url(audio_url: str) -> None:
    parsed = urlparse(audio_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise InvalidAudioURLError("audio_url must be a valid HTTP(S) URL")


def _suffix_for_url(audio_url: str) -> str:
    suffix = Path(urlparse(audio_url).path).suffix
    return suffix if 0 < len(suffix) <= 10 else ".audio"


def is_youtube_url(audio_url: str) -> bool:
    """Whether a validated URL targets a canonical YouTube hostname."""

    host = (urlparse(audio_url).hostname or "").rstrip(".").lower()
    return host in {"youtube.com", "youtu.be"} or host.endswith((".youtube.com", ".youtu.be"))


async def _download_direct_audio(audio_url: str, settings: Settings) -> Path:
    """Download audio to a caller-owned temporary path.

    The caller must unlink the returned path after decoding. The v1 URL policy
    deliberately permits any reachable HTTP(S) host; it does not add SSRF
    network filtering.
    """

    _validate_url(audio_url)
    temp_file = NamedTemporaryFile(delete=False, suffix=_suffix_for_url(audio_url))
    path = Path(temp_file.name)
    received = 0
    try:
        async with httpx.AsyncClient(timeout=settings.audio_download_timeout_seconds) as client:
            async with client.stream("GET", audio_url, follow_redirects=True) as response:
                if response.is_error:
                    raise InvalidAudioURLError(
                        f"Could not download audio (upstream status {response.status_code})"
                    )
                content_type = response.headers.get("content-type", "").lower()
                if not content_type.split(";", maxsplit=1)[0].strip().startswith("audio/"):
                    raise InvalidAudioURLError("Remote resource must have an audio Content-Type")
                content_length = response.headers.get("content-length")
                if content_length:
                    try:
                        if int(content_length) > settings.max_audio_size_bytes:
                            raise DownloadTooLargeError("Audio download exceeds the configured size limit")
                    except ValueError:
                        pass
                async for chunk in response.aiter_bytes():
                    received += len(chunk)
                    if received > settings.max_audio_size_bytes:
                        raise DownloadTooLargeError("Audio download exceeds the configured size limit")
                    temp_file.write(chunk)
        if received == 0:
            raise InvalidAudioURLError("Downloaded audio is empty")
        return path
    except (InvalidAudioURLError, DownloadTooLargeError):
        path.unlink(missing_ok=True)
        raise
    except httpx.HTTPError as exc:
        path.unlink(missing_ok=True)
        raise InvalidAudioURLError("Could not download audio from audio_url") from exc
    except Exception:
        path.unlink(missing_ok=True)
        raise
    finally:
        temp_file.close()


async def download_audio(audio_url: str, settings: Settings) -> Path:
    """Download direct audio or obtain audio from a supported video source."""

    _validate_url(audio_url)
    if is_youtube_url(audio_url):
        return await asyncio.to_thread(download_youtube_audio, audio_url, settings)
    return await _download_direct_audio(audio_url, settings)


def remove_file(path: Path) -> None:
    """Best-effort removal used for both input and generated temporary files."""

    path.unlink(missing_ok=True)
    if path.parent.name.startswith("song-analyzer-ytdlp-"):
        shutil.rmtree(path.parent, ignore_errors=True)
