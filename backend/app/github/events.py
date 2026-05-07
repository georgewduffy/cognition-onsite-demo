"""Server-sent events fanout for GitHub webhook updates."""

from __future__ import annotations

import asyncio
import json
from typing import Any

from fastapi.responses import StreamingResponse

_WEBHOOK_EVENT_VERSION = 0
_WEBHOOK_SUBSCRIBERS: set[asyncio.Queue[dict[str, Any]]] = set()


def webhook_event_stream() -> StreamingResponse:
    queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=10)
    _WEBHOOK_SUBSCRIBERS.add(queue)

    async def stream():
        try:
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15)
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
                    continue
                yield f"event: github-webhook\ndata: {json.dumps(event)}\n\n"
        finally:
            _WEBHOOK_SUBSCRIBERS.discard(queue)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


def should_refresh_vulnerabilities(event: str | None, action: str | None) -> bool:
    return event in {"issues", "pull_request"} and action in {
        "closed",
        "edited",
        "labeled",
        "opened",
        "ready_for_review",
        "reopened",
        "synchronize",
        "unlabeled",
    }


def publish_webhook_update(
    *,
    event: str,
    action: str | None,
    issue_number: int | None,
    delivery_id: str | None,
) -> None:
    global _WEBHOOK_EVENT_VERSION

    _WEBHOOK_EVENT_VERSION += 1
    payload = {
        "version": _WEBHOOK_EVENT_VERSION,
        "event": event,
        "action": action,
        "issue_number": issue_number,
        "delivery_id": delivery_id,
    }
    for queue in tuple(_WEBHOOK_SUBSCRIBERS):
        try:
            queue.put_nowait(payload)
        except asyncio.QueueFull:
            pass
