from mitosys.models import AgentTree, EffortScore, MitosysEvent, MitosysResult, SubResult, SubTask

SAMPLE_PAYLOAD = {
    "task": "Test task",
    "final_answer": "Test answer",
    "sub_tasks": [
        {"subtask": "Research antioxidants", "effort_hint": 5},
        "Plain string subtask",
    ],
    "sub_results": [
        {"agent": "subagent_1", "subtask": "Research antioxidants", "result": "Found data."},
    ],
    "tree": {
        "name": "root",
        "decision": "",
        "effort_hint": 0,
        "children": [
            {"name": "subagent_1", "decision": "execute", "effort_hint": 5, "children": []},
            {
                "name": "subagent_2",
                "decision": "propose->approved",
                "effort_hint": 8,
                "children": [
                    {"name": "subagent_2_1", "decision": "execute", "effort_hint": 4, "children": []},
                ],
            },
        ],
    },
    "effort": {
        "score": 7,
        "breadth": 3,
        "depth": 5,
        "recommended_agents": 3,
        "reasoning": "Task spans multiple domains.",
        "recursion_depth": 0,
    },
}


def test_parse_result():
    result = MitosysResult.from_dict(SAMPLE_PAYLOAD, elapsed=1.5)
    assert result.task == "Test task"
    assert result.final_answer == "Test answer"
    assert result.elapsed_seconds == 1.5
    assert len(result.sub_tasks) == 2
    assert result.sub_tasks[0].subtask == "Research antioxidants"
    assert result.sub_tasks[0].effort_hint == 5
    assert result.sub_tasks[1].subtask == "Plain string subtask"


def test_effort_score():
    result = MitosysResult.from_dict(SAMPLE_PAYLOAD)
    assert result.effort.score == 7
    assert result.effort.recommended_agents == 3
    assert result.effort.reasoning == "Task spans multiple domains."


def test_agent_tree_walk():
    tree = AgentTree.from_dict(SAMPLE_PAYLOAD["tree"])
    nodes = list(tree.walk())
    # root + subagent_1 + subagent_2 + subagent_2_1
    assert len(nodes) == 4


def test_agent_tree_total_agents():
    result = MitosysResult.from_dict(SAMPLE_PAYLOAD)
    assert result.total_agents == 4


def test_agent_tree_max_depth():
    result = MitosysResult.from_dict(SAMPLE_PAYLOAD)
    assert result.max_depth == 2


def test_missing_fields_tolerated():
    result = MitosysResult.from_dict({})
    assert result.task == ""
    assert result.final_answer == ""
    assert result.tree.name == "root"
    assert result.effort.score == 0


def test_event_typed_properties():
    raw = {"type": "effort", "score": 9, "breadth": 4, "depth": 8, "recommended_agents": 6}
    event = MitosysEvent.from_dict(raw)
    assert event.type == "effort"
    assert event.score == 9
    assert event.recommended_agents == 6
    assert event.agent is None
