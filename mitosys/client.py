from __future__ import annotations

import asyncio
import os
import time
from typing import AsyncIterator, Optional

import httpx

from mitosys.config import DEFAULT_BACKEND_URL, DEFAULT_TIMEOUT_SECONDS, ENV_VAR_URL
from mitosys.exceptions import MitosysBackendError, MitosysNetworkError
from mitosys.models import MitosysEvent, MitosysResult
from mitosys.streamer import stream_events


class MitosysClient:
    """Core SDK client. All framework adapters and the CLI use this."""

    def __init__(
        self,
        url: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        http_client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        if url:
            self.url = url.rstrip("/")
        else:
            env = os.environ.get(ENV_VAR_URL)
            self.url = env.rstrip("/") if env else DEFAULT_BACKEND_URL
        self.timeout = float(timeout)
        self._owned_client = http_client is None
        self._http = http_client or httpx.AsyncClient(timeout=self.timeout)

    async def aclose(self) -> None:
        if self._owned_client:
            await self._http.aclose()

    # ── health ────────────────────────────────────────────────────────────────

    async def ahealth(self) -> bool:
        try:
            resp = await self._http.get(f"{self.url}/health", timeout=10)
            resp.raise_for_status()
            return resp.json().get("status") == "ok"
        except httpx.HTTPStatusError as exc:
            raise MitosysBackendError(exc.response.text, exc.response.status_code) from exc
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            raise MitosysNetworkError(str(exc)) from exc

    def health(self) -> bool:
        return asyncio.run(self.ahealth())

    # ── blocking run ─────────────────────────────────────────────────────────

    async def arun(self, task: str, *, timeout: Optional[float] = None) -> MitosysResult:
        t = timeout or self.timeout
        start = time.monotonic()
        try:
            resp = await self._http.post(
                f"{self.url}/run",
                json={"task": task},
                timeout=t,
            )
            resp.raise_for_status()
            return MitosysResult.from_dict(resp.json(), elapsed=time.monotonic() - start)
        except httpx.HTTPStatusError as exc:
            raise MitosysBackendError(exc.response.text, exc.response.status_code) from exc
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            raise MitosysNetworkError(str(exc)) from exc

    def run(self, task: str, **kwargs) -> MitosysResult:
        return asyncio.run(self.arun(task, **kwargs))

    # ── streaming ────────────────────────────────────────────────────────────

    async def astream(
        self, task: str, *, timeout: Optional[float] = None
    ) -> AsyncIterator[MitosysEvent]:
        """Async generator — yields typed MitosysEvent objects as they arrive.

        Note: streaming is async-only by design; there is no sync `stream`.
        """
        t = timeout or self.timeout
        try:
            async for event in stream_events(self._http, self.url, task, t):
                yield event
        except httpx.HTTPStatusError as exc:
            raise MitosysBackendError(exc.response.text, exc.response.status_code) from exc
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            raise MitosysNetworkError(str(exc)) from exc
