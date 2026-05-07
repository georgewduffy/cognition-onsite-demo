from __future__ import annotations

from collections.abc import AsyncIterator

from fastapi import Depends

from app.config import Settings, get_settings
from app.github.client import GitHubClient
from app.github.constants import VULNERABILITY_LABEL

__all__ = ["VULNERABILITY_LABEL", "get_client"]


async def get_client(
    settings: Settings = Depends(get_settings),
) -> AsyncIterator[GitHubClient]:
    """FastAPI dependency yielding a GitHubClient scoped to the request."""
    client = GitHubClient(settings)
    try:
        yield client
    finally:
        await client.aclose()
