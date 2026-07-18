"""Pitch transposition API route."""

from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.core.config import Settings, get_settings
from app.core.security import verify_token
from app.schemas.transpose import TransposeRequest
from app.services.audio_loader import download_audio, remove_file
from app.services.transform import encode_mp3, transpose_audio

router = APIRouter(tags=["audio transformation"], dependencies=[Depends(verify_token)])

_ERROR_RESPONSES = {
    400: {"description": "Invalid URL, non-audio resource, or audio processing failure."},
    401: {"description": "Missing or invalid bearer token."},
    413: {"description": "Audio download exceeds the configured size limit."},
    500: {"description": "Unexpected server error."},
}


async def _stream_audio(path) -> AsyncIterator[bytes]:
    try:
        with path.open("rb") as audio_file:
            while chunk := audio_file.read(64 * 1024):
                yield chunk
    finally:
        remove_file(path)


@router.post(
    "/transpose",
    response_class=StreamingResponse,
    summary="Transpose a musical audio file",
    description=(
        "Downloads a direct audio URL or obtains audio from a YouTube URL, shifts its pitch "
        "by the requested semitones, and returns an MP3 file."
    ),
    responses={
        200: {"content": {"audio/mpeg": {}}, "description": "Transposed MP3 audio."},
        **_ERROR_RESPONSES,
    },
)
async def transpose(
    request: TransposeRequest, settings: Settings = Depends(get_settings)
) -> StreamingResponse:
    input_path = await download_audio(request.audio_url, settings)
    try:
        wav_path = transpose_audio(input_path, request.semitones)
    finally:
        remove_file(input_path)
    try:
        output_path = encode_mp3(wav_path)
    finally:
        remove_file(wav_path)
    return StreamingResponse(
        _stream_audio(output_path),
        media_type="audio/mpeg",
        headers={"Content-Disposition": 'attachment; filename="transposed.mp3"'},
    )
