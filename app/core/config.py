"""Typed application settings loaded from the environment."""

from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for request authentication and audio downloads."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    api_token: SecretStr = Field(..., min_length=1, validation_alias="API_TOKEN")
    max_audio_size_bytes: int = Field(
        default=20 * 1024 * 1024, gt=0, validation_alias="MAX_AUDIO_SIZE_BYTES"
    )
    audio_download_timeout_seconds: float = Field(
        default=15.0, gt=0, validation_alias="AUDIO_DOWNLOAD_TIMEOUT_SECONDS"
    )


@lru_cache
def load_settings() -> Settings:
    """Load settings once for the process."""

    return Settings()


async def get_settings() -> Settings:
    """Return cached settings without dispatching a dependency to a threadpool."""

    return load_settings()
