"""Shared test setup."""

import os

os.environ.setdefault("API_TOKEN", "test-token")

import pytest
import httpx

from app.core.config import load_settings
from app.main import app


@pytest.fixture(autouse=True)
def reset_settings_cache() -> None:
    load_settings.cache_clear()
    yield
    load_settings.cache_clear()


@pytest.fixture
async def client() -> httpx.AsyncClient:
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client
