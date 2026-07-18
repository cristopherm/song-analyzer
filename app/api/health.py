"""Unauthenticated health endpoint."""

from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health", summary="Check service health", description="Public liveness endpoint.")
async def health() -> dict[str, str]:
    return {"status": "ok"}
