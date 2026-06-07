from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterator, List, Optional


@dataclass
class EffortScore:
    score: int
    breadth: int
    depth: int
    recommended_agents: int
    reasoning: str
    recursion_depth: int = 0

    @classmethod
    def from_dict(cls, d: dict) -> EffortScore:
        return cls(
            score=d.get("score", 0),
            breadth=d.get("breadth", 0),
            depth=d.get("depth", 0),
            recommended_agents=d.get("recommended_agents", 0),
            reasoning=d.get("reasoning", ""),
            recursion_depth=d.get("recursion_depth", 0),
        )


@dataclass
class SubTask:
    subtask: str
    effort_hint: int = 0

    @classmethod
    def from_dict(cls, d: object) -> SubTask:
        if isinstance(d, str):
            return cls(subtask=d)
        if isinstance(d, dict):
            return cls(
                subtask=d.get("subtask", ""),
                effort_hint=int(d.get("effort_hint") or 0),
            )
        return cls(subtask=str(d))


@dataclass
class SubResult:
    agent: str
    subtask: str
    result: str

    @classmethod
    def from_dict(cls, d: dict) -> SubResult:
        return cls(
            agent=d.get("agent", ""),
            subtask=d.get("subtask", ""),
            result=d.get("result", ""),
        )


@dataclass
class AgentTree:
    name: str
    subtask: str = ""
    decision: str = ""
    effort_hint: int = 0
    result: str = ""
    children: List[AgentTree] = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict) -> AgentTree:
        return cls(
            name=d.get("name", "root"),
            subtask=d.get("subtask", ""),
            decision=d.get("decision", ""),
            effort_hint=int(d.get("effort_hint") or 0),
            result=d.get("result", ""),
            children=[cls.from_dict(c) for c in d.get("children", [])],
        )

    def walk(self) -> Iterator[AgentTree]:
        yield self
        for child in self.children:
            yield from child.walk()

    def total_agents(self) -> int:
        return sum(1 for _ in self.walk())

    def max_depth(self) -> int:
        if not self.children:
            return 0
        return 1 + max(c.max_depth() for c in self.children)


@dataclass
class MitosysEvent:
    """A single SSE event from the backend. Use typed properties for autocomplete."""

    type: str
    raw: dict

    @classmethod
    def from_dict(cls, d: dict) -> MitosysEvent:
        return cls(type=d.get("type", "unknown"), raw=d)

    # ── typed accessors ──────────────────────────────────────────────────────
    @property
    def message(self) -> Optional[str]:
        return self.raw.get("message")

    @property
    def agent(self) -> Optional[str]:
        return self.raw.get("agent")

    @property
    def score(self) -> Optional[int]:
        return self.raw.get("score")

    @property
    def breadth(self) -> Optional[int]:
        return self.raw.get("breadth")

    @property
    def depth(self) -> Optional[int]:
        return self.raw.get("depth")

    @property
    def recommended_agents(self) -> Optional[int]:
        return self.raw.get("recommended_agents")

    @property
    def reasoning(self) -> Optional[str]:
        return self.raw.get("reasoning")

    @property
    def decision(self) -> Optional[str]:
        return self.raw.get("decision")

    @property
    def approved(self) -> Optional[bool]:
        return self.raw.get("approved")

    @property
    def final_answer(self) -> Optional[str]:
        return self.raw.get("final_answer")

    @property
    def tree(self) -> Optional[AgentTree]:
        t = self.raw.get("tree")
        return AgentTree.from_dict(t) if isinstance(t, dict) else None


@dataclass
class MitosysResult:
    task: str
    final_answer: str
    sub_tasks: List[SubTask]
    sub_results: List[SubResult]
    tree: AgentTree
    effort: EffortScore
    elapsed_seconds: float = 0.0
    raw: dict = field(default_factory=dict)

    @property
    def total_agents(self) -> int:
        return self.tree.total_agents()

    @property
    def max_depth(self) -> int:
        return self.tree.max_depth()

    @classmethod
    def from_dict(cls, d: dict, elapsed: float = 0.0) -> MitosysResult:
        tree_d = d.get("tree") or {}
        effort_d = d.get("effort") or {}
        return cls(
            task=d.get("task", ""),
            final_answer=d.get("final_answer", ""),
            sub_tasks=[SubTask.from_dict(st) for st in d.get("sub_tasks", [])],
            sub_results=[SubResult.from_dict(sr) for sr in d.get("sub_results", [])],
            tree=AgentTree.from_dict(tree_d) if tree_d else AgentTree(name="root"),
            effort=EffortScore.from_dict(effort_d) if effort_d else EffortScore(
                score=0, breadth=0, depth=0, recommended_agents=0, reasoning=""
            ),
            elapsed_seconds=elapsed,
            raw=d,
        )
