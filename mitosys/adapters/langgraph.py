"""LangGraph adapter for Mitosys.

Usage::

    from mitosys.adapters.langgraph import mitosys_node
    from langgraph.graph import StateGraph

    graph = StateGraph(dict)
    graph.add_node("delegate", mitosys_node())
    # State must contain a "task" key; result is written to "mitosys_result".

Install the extra: ``pip install mitosys[langgraph]``
"""

from __future__ import annotations

from typing import Callable, Optional

from mitosys.client import MitosysClient


def mitosys_node(client: Optional[MitosysClient] = None) -> Callable[[dict], dict]:
    """Return a LangGraph node function that routes the state's ``task`` through Mitosys.

    The node reads ``state["task"]`` and writes the synthesized answer into
    ``state["mitosys_result"]``.
    """
    try:
        import langgraph  # noqa: F401 — presence check only
    except ImportError as exc:
        raise ImportError(
            "The LangGraph adapter requires `pip install mitosys[langgraph]`."
        ) from exc

    _client = client or MitosysClient()

    async def _node(state: dict) -> dict:
        task = state.get("task", "")
        if not task:
            raise ValueError("LangGraph state must contain a non-empty 'task' key.")
        result = await _client.arun(task)
        return {**state, "mitosys_result": result.final_answer}

    return _node
