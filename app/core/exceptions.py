"""Domain exceptions and their HTTP representation."""

from fastapi import Request, status
from fastapi.responses import JSONResponse


class InvalidAudioURLError(Exception):
    """The URL cannot be downloaded as a supported audio resource."""


class DownloadTooLargeError(Exception):
    """The remote resource exceeded the configured byte limit."""


class AudioProcessingError(Exception):
    """Audio decoding, analysis, or transformation failed."""


async def invalid_audio_url_handler(_: Request, exc: InvalidAudioURLError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content={"detail": str(exc)})


async def download_too_large_handler(_: Request, exc: DownloadTooLargeError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, content={"detail": str(exc)}
    )


async def audio_processing_handler(_: Request, exc: AudioProcessingError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content={"detail": str(exc)})


async def unhandled_exception_handler(_: Request, __: Exception) -> JSONResponse:
    """Do not leak library or filesystem details in unexpected failures."""

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )
