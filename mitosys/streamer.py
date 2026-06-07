from __future__ import annotations

import json
from typing import AsyncIterator

import httpx

from mitosys.models import MitosysEvent


async def stream_events(
    client: httpx.AsyncClient,
    url: str,
    task: str,
    timeout: float,
) -> AsyncIterator[MitosysEvent]:
    """POST to /run/stream and yield typed MitosysEvent objects."""
    async with client.stream(
        "POST",
        f"{url}/run/stream",
        json={"task": task},
        timeout=timeout,
    ) as response:
        response.raise_for_status()
        async for line in response.aiter_lines():
            line = line.strip()
            if not line.startswith("data: "):
                continue
            try:
                payload = json.loads(line[6:])
            except Exception:
                continue
            event = MitosysEvent.from_dict(payload)
            yield event
            if event.type in ("done", "error"):
                return
