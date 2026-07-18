"""Analysis API route."""

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.core.security import verify_token
from app.schemas.analyze import AnalyzeRequest, AnalyzeResponse
from app.services.analysis import analyze_audio
from app.services.audio_loader import download_audio, remove_file

router = APIRouter(tags=["audio analysis"], dependencies=[Depends(verify_token)])

_ERROR_RESPONSES = {
    400: {"description": "Invalid URL, non-audio resource, or audio processing failure."},
    401: {"description": "Missing or invalid bearer token."},
    413: {"description": "Audio download exceeds the configured size limit."},
    500: {"description": "Unexpected server error."},
}


@router.post(
    "/analyze",
    response_model=AnalyzeResponse,
    summary="Analyze a musical audio file",
    description=(
        "Downloads a direct audio URL or obtains audio from a YouTube URL, then estimates "
        "tempo, key, and duration; set include_chords to true to also estimate time-aligned chords."
    ),
    responses=_ERROR_RESPONSES,
)
async def analyze(
    request: AnalyzeRequest, settings: Settings = Depends(get_settings)
) -> AnalyzeResponse:
    input_path = await download_audio(request.audio_url, settings)
    try:
        return AnalyzeResponse(**analyze_audio(input_path, include_chords=request.include_chords))
    finally:
        remove_file(input_path)
