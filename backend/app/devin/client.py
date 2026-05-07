from __future__ import annotations

import time
from typing import Any

import httpx

from app.config import Settings


class DevinClient:
    """Async HTTP client for the Devin v3 Organization API.

    Wraps httpx.AsyncClient with bearer auth and a base URL scoped to the
    configured organization. One instance per request; call `aclose()` when
    done.
    """

    def __init__(self, settings: Settings, timeout: float = 30.0):
        self._org_id = settings.devin_org_id
        self._create_as_user_id = settings.devin_create_as_user_id
        self._client = httpx.AsyncClient(
            base_url=settings.devin_api_base_url,
            headers={
                "Authorization": f"Bearer {settings.devin_api_key.get_secret_value()}",
                "Content-Type": "application/json",
            },
            timeout=timeout,
        )

    async def aclose(self) -> None:
        """Close the underlying HTTP connection pool."""
        await self._client.aclose()

    def _org_path(self, suffix: str = "") -> str:
        """Build an org-scoped API path."""
        return f"/organizations/{self._org_id}{suffix}"

    async def list_sessions(self, limit: int = 10) -> dict[str, Any]:
        """List recent Devin sessions for the org."""
        resp = await self._client.get(
            self._org_path("/sessions"), params={"limit": limit}
        )
        resp.raise_for_status()
        return resp.json()

    async def create_session(
        self, prompt: str, *, idempotent: bool | None = None, **extra: Any
    ) -> dict[str, Any]:
        """Start a new Devin session with the given prompt."""
        payload: dict[str, Any] = {"prompt": prompt}
        if self._create_as_user_id:
            payload["create_as_user_id"] = self._create_as_user_id
        payload.update(
            {key: value for key, value in extra.items() if value is not None}
        )
        resp = await self._client.post(self._org_path("/sessions"), json=payload)
        resp.raise_for_status()
        return resp.json()

    async def get_session(self, session_id: str) -> dict[str, Any]:
        """Fetch a session by id."""
        resp = await self._client.get(self._org_path(f"/sessions/{session_id}"))
        resp.raise_for_status()
        return resp.json()

    async def get_usage_metrics(
        self, *, time_after: int | None = None, time_before: int | None = None
    ) -> dict[str, Any]:
        """Fetch organization usage metrics when the service user can view them."""
        resp = await self._client.get(
            self._org_path("/metrics/usage"),
            params=_compact_params(
                {"time_after": time_after, "time_before": time_before}
            ),
        )
        resp.raise_for_status()
        return resp.json()

    async def get_session_metrics(
        self, *, time_after: int | None = None, time_before: int | None = None
    ) -> dict[str, Any]:
        """Fetch organization session metrics for a time range."""
        time_after, time_before = _default_metric_window(time_after, time_before)
        resp = await self._client.get(
            self._org_path("/metrics/sessions"),
            params={"time_after": time_after, "time_before": time_before},
        )
        resp.raise_for_status()
        return resp.json()

    async def get_pr_metrics(
        self, *, time_after: int | None = None, time_before: int | None = None
    ) -> dict[str, Any]:
        """Fetch organization PR metrics for a time range."""
        time_after, time_before = _default_metric_window(time_after, time_before)
        resp = await self._client.get(
            self._org_path("/metrics/prs"),
            params={"time_after": time_after, "time_before": time_before},
        )
        resp.raise_for_status()
        return resp.json()

    async def get_daily_consumption(
        self, *, time_after: int | None = None, time_before: int | None = None
    ) -> dict[str, Any]:
        """Fetch organization daily consumption when billing permissions allow it."""
        resp = await self._client.get(
            self._org_path("/consumption/daily"),
            params=_compact_params(
                {"time_after": time_after, "time_before": time_before}
            ),
        )
        resp.raise_for_status()
        return resp.json()

    async def generate_session_insights(self, session_id: str) -> dict[str, Any]:
        """Trigger generation of insights for a completed Devin session."""
        devin_id = _devin_id(session_id)
        resp = await self._client.post(
            self._org_path(f"/sessions/{devin_id}/insights/generate")
        )
        resp.raise_for_status()
        return resp.json()

    async def get_session_insights(self, session_id: str) -> dict[str, Any]:
        """Fetch generated insights for a Devin session."""
        devin_id = _devin_id(session_id)
        resp = await self._client.get(
            self._org_path(f"/sessions/{devin_id}/insights")
        )
        resp.raise_for_status()
        return resp.json()

    async def list_playbooks(
        self, *, first: int = 100, after: str | None = None
    ) -> dict[str, Any]:
        """List org-level playbooks visible to the service user."""
        resp = await self._client.get(
            self._org_path("/playbooks"),
            params=_compact_params({"first": first, "after": after}),
        )
        resp.raise_for_status()
        return resp.json()

    async def create_playbook(
        self, *, title: str, body: str, macro: str | None = None
    ) -> dict[str, Any]:
        """Create an org-level playbook."""
        resp = await self._client.post(
            self._org_path("/playbooks"),
            json={"title": title, "body": body, "macro": macro},
        )
        resp.raise_for_status()
        return resp.json()

    async def get_playbook(self, playbook_id: str) -> dict[str, Any]:
        """Fetch an org-level playbook by id."""
        resp = await self._client.get(self._org_path(f"/playbooks/{playbook_id}"))
        resp.raise_for_status()
        return resp.json()

    async def update_playbook(
        self,
        playbook_id: str,
        *,
        title: str,
        body: str,
        macro: str | None = None,
    ) -> dict[str, Any]:
        """Update an org-level playbook."""
        resp = await self._client.put(
            self._org_path(f"/playbooks/{playbook_id}"),
            json={"title": title, "body": body, "macro": macro},
        )
        resp.raise_for_status()
        return resp.json()

    async def ping(self) -> dict[str, Any]:
        """Verify credentials by listing one session."""
        data = await self.list_sessions(limit=1)
        return {
            "ok": True,
            "total": data.get("total"),
            "first_item_keys": list((data.get("items") or [{}])[0].keys())[:10],
        }


def _compact_params(params: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in params.items() if value is not None}


def _default_metric_window(
    time_after: int | None, time_before: int | None
) -> tuple[int, int]:
    if time_before is None:
        time_before = int(time.time())
    if time_after is None:
        time_after = time_before - 30 * 24 * 60 * 60
    return time_after, time_before


def _devin_id(session_id: str) -> str:
    if session_id.startswith("devin-"):
        return session_id
    return f"devin-{session_id}"
