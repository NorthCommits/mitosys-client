"""AutoGen adapter for Mitosys.

Usage::

    from mitosys.adapters.autogen import MitosysTool
    from autogen_agentchat.agents import AssistantAgent

    mitosys_tool = MitosysTool()
    agent = AssistantAgent(
        name="researcher",
        model_client=...,
        tools=[mitosys_tool.as_function_tool()],
    )

Install the extra: ``pip install mitosys[autogen]``
"""

from __future__ import annotations

from typing import Optional

from mitosys.client import MitosysClient


class MitosysTool:
    """Wraps MitosysClient as an AutoGen FunctionTool."""

    def __init__(self, client: Optional[MitosysClient] = None) -> None:
        self._client = client or MitosysClient()

    def as_function_tool(self) -> object:
        """Return an AutoGen FunctionTool that delegates tasks to Mitosys."""
        try:
            from autogen_agentchat.tools import FunctionTool
        except ImportError as exc:
            raise ImportError(
                "The AutoGen adapter requires `pip install mitosys[autogen]`."
            ) from exc

        client = self._client

        async def _delegate_to_mitosys(task: str) -> str:
            """Delegate a complex task to the Mitosys multi-agent system and return the synthesized answer."""
            result = await client.arun(task)
            return result.final_answer

        return FunctionTool(
            _delegate_to_mitosys,
            description=(
                "Delegate a complex task to the Mitosys multi-agent system. "
                "Mitosys decomposes the task, runs sub-agents in parallel, and "
                "synthesizes a comprehensive final answer."
            ),
        )
