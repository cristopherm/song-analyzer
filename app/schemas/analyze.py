"""Schemas for music analysis."""

from pydantic import BaseModel, ConfigDict, Field


class AnalyzeRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"audio_url": "https://example.com/song.mp3"},
                {"audio_url": "https://www.youtube.com/watch?v=VIDEO_ID"},
            ]
        }
    )

    audio_url: str = Field(
        ..., min_length=1, description="HTTP(S) URL for direct audio or a YouTube video."
    )


class AnalyzeResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"bpm": 128.0, "key": "A minor", "duration_seconds": 214.5}]
        }
    )

    bpm: float = Field(..., gt=0, description="Estimated tempo in beats per minute.")
    key: str = Field(..., description="Estimated key, for example `A minor`.")
    duration_seconds: float = Field(..., gt=0, description="Audio duration in seconds.")
