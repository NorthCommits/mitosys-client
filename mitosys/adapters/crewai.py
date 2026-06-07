"""CrewAI adapter for Mitosys.

Usage::

    from mitosys.adapters.crewai import MitosysAgent
    from crewai import Crew, Task

    heavy = MitosysAgent(role="Heavy task specialist")
    crew = Crew(agents=[heavy], tasks=[Task(description="...", agent=heavy)])
    crew.kickoff()

Install the extra: ``pip install mitosys[crewai]``
"""

from __future__ import annotations

from typing import Optional

from mitosys.client import MitosysClient


class MitosysAgent:
    """A CrewAI-compatible agent that delegates execution to Mitosys."""

    def __init__(
        self,
        role: str = "Heavy task specialist",
        client: Optional[MitosysClient] = None,
        **crewai_kwargs,
    ) -> None:
        try:
            from crewai import Agent
        except ImportError as exc:
            raise ImportError(
                "The CrewAI adapter requires `pip install mitosys[crewai]`."
            ) from exc

        self._client = client or MitosysClient()
        self._agent = Agent(role=role, **crewai_kwargs)

    def execute(self, task: str) -> str:
        """Run a task through Mitosys and return the synthesized answer."""
        result = self._client.run(task)
        return result.final_answer

    def __getattr__(self, name: str) -> object:
        return getattr(self._agent, name)
