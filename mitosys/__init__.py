"""Mitosys — controlled mitosis for AI agents.

Uncontrolled division is cancer. Mitosys is controlled mitosis.

Quick start::

    import mitosys

    # sync
    result = mitosys.run("Analyze Q3 sales data across all regions")
    print(result.final_answer)

    # async
    result = await mitosys.arun("Analyze Q3 sales data")

    # streaming
    async for event in mitosys.astream("Write a market report"):
        if event.type == "effort":
            print(f"Effort: {event.score}/10")
"""

from __future__ import annotations

__version__ = "0.3.0"

import asyncio as _asyncio
from typing import AsyncIterator as _AsyncIterator

from mitosys.client import MitosysClient
from mitosys.exceptions import MitosysBackendError, MitosysError, MitosysNetworkError
from mitosys.models import (
    AgentTree,
    EffortScore,
    MitosysEvent,
    MitosysResult,
    SubResult,
    SubTask,
)

# ── module-level convenience helpers ─────────────────────────────────────────

_default_client: MitosysClient | None = None


def _get_default_client() -> MitosysClient:
    global _default_client
    if _default_client is None:
        _default_client = MitosysClient()
    return _default_client


async def arun(task: str, **kwargs) -> MitosysResult:
    """Async: run a task through Mitosys and return the full result."""
    return await _get_default_client().arun(task, **kwargs)


def run(task: str, **kwargs) -> MitosysResult:
    """Sync wrapper around arun. Convenient for scripts and notebooks."""
    return _asyncio.run(_get_default_client().arun(task, **kwargs))


def astream(task: str, **kwargs) -> _AsyncIterator[MitosysEvent]:
    """Return an async iterator of live events as the lifecycle progresses."""
    return _get_default_client().astream(task, **kwargs)


__all__ = [
    "__version__",
    "MitosysClient",
    "MitosysResult",
    "MitosysEvent",
    "SubTask",
    "SubResult",
    "AgentTree",
    "EffortScore",
    "MitosysError",
    "MitosysNetworkError",
    "MitosysBackendError",
    "run",
    "arun",
    "astream",
]
