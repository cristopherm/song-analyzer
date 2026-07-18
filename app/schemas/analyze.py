"""Schemas for music analysis."""

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AnalyzeRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"audio_url": "https://example.com/song.mp3"},
                {
                    "audio_url": "https://www.youtube.com/watch?v=VIDEO_ID",
                    "include_chords": True,
                },
            ]
        }
    )

    audio_url: str = Field(
        ..., min_length=1, description="HTTP(S) URL for direct audio or a YouTube video."
    )
    include_chords: bool = Field(
        default=False,
        description="When true, estimates time-aligned chords; disabled by default.",
    )


class ChordSegment(BaseModel):
    """An estimated chord active during an interval of the audio."""

    chord: str = Field(..., min_length=1, description="Estimated chord, such as `A minor` or `N`.")
    start_seconds: float = Field(..., ge=0, description="Start of the chord segment in seconds.")
    end_seconds: float = Field(..., gt=0, description="End of the chord segment in seconds.")

    @model_validator(mode="after")
    def validate_interval(self) -> "ChordSegment":
        if self.end_seconds <= self.start_seconds:
            raise ValueError("end_seconds must be greater than start_seconds")
        return self


class AnalyzeResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "bpm": 128.0,
                    "key": "A minor",
                    "duration_seconds": 214.5,
                    "chords": [
                        {"chord": "A minor", "start_seconds": 0.0, "end_seconds": 2.3}
                    ],
                }
            ]
        }
    )

    bpm: float = Field(..., gt=0, description="Estimated tempo in beats per minute.")
    key: str = Field(..., description="Estimated key, for example `A minor`.")
    duration_seconds: float = Field(..., gt=0, description="Audio duration in seconds.")
    chords: list[ChordSegment] = Field(
        default_factory=list, description="Estimated time-aligned chord segments."
    )

    @model_validator(mode="after")
    def validate_chord_bounds(self) -> "AnalyzeResponse":
        if any(segment.end_seconds > self.duration_seconds for segment in self.chords):
            raise ValueError("chord end_seconds must not exceed duration_seconds")
        return self
