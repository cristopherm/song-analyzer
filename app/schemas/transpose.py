"""Schemas for pitch transposition."""

from pydantic import BaseModel, ConfigDict, Field


class TransposeRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"audio_url": "https://example.com/song.mp3", "semitones": 2}]
        }
    )

    audio_url: str = Field(..., min_length=1, description="HTTP(S) URL for the audio file.")
    semitones: int = Field(
        ..., ge=-24, le=24, description="Pitch displacement in semitones, from -24 to 24."
    )
