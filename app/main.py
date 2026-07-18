"""FastAPI application entrypoint."""

from fastapi import FastAPI

from app.api import analyze, health, transpose
from app.core.exceptions import (
    AudioProcessingError,
    DownloadTooLargeError,
    InvalidAudioURLError,
    audio_processing_handler,
    download_too_large_handler,
    invalid_audio_url_handler,
    unhandled_exception_handler,
)

app = FastAPI(
    title="Audio Analyzer API",
    version="0.1.0",
    description="Stateless API for music analysis and pitch transposition from audio URLs.",
)
app.add_exception_handler(InvalidAudioURLError, invalid_audio_url_handler)
app.add_exception_handler(DownloadTooLargeError, download_too_large_handler)
app.add_exception_handler(AudioProcessingError, audio_processing_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)

app.include_router(health.router)
app.include_router(analyze.router)
app.include_router(transpose.router)
