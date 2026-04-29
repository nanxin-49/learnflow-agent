import asyncio
from types import SimpleNamespace
from uuid import uuid4

from app.workflows.learning_path_workflow import LearningPathGenerationWorkflow


class FakeLearningRepository:
    def __init__(self, goal) -> None:
        self.goal = goal
        self.created_nodes: list[dict] = []

    async def get_learning_goal_by_id(self, _session, _learning_goal_id):
        return self.goal

    async def create_learning_path_with_nodes(
        self,
        _session,
        *,
        knowledge_base_id,
        learning_goal_id,
        title,
        description,
        nodes,
        status,
    ):
        self.created_nodes = nodes
        path_id = uuid4()
        now = getattr(self.goal, "created_at")
        node_rows = []
        for index, node in enumerate(nodes, start=1):
            node_rows.append(
                SimpleNamespace(
                    id=uuid4(),
                    learning_path_id=path_id,
                    title=node["title"],
                    description=node.get("description"),
                    order_index=index,
                    difficulty=node.get("difficulty"),
                    estimated_minutes=node.get("estimated_minutes"),
                    prerequisites=node.get("prerequisites", []),
                    key_concepts=node.get("key_concepts", []),
                    status="pending",
                    created_at=now,
                    updated_at=now,
                )
            )
        return SimpleNamespace(
            id=path_id,
            knowledge_base_id=knowledge_base_id,
            learning_goal_id=learning_goal_id,
            title=title,
            description=description,
            status=status,
            nodes=node_rows,
            created_at=now,
            updated_at=now,
        )


class FakeLLMProvider:
    async def generate(self, *, system_prompt: str, user_prompt: str) -> str:
        _ = system_prompt
        _ = user_prompt
        return """{
  "title": "Agent Development Path",
  "description": "A practical roadmap",
  "nodes": [
    {
      "title": "Agent Fundamentals",
      "description": "Core concepts",
      "difficulty": "beginner",
      "estimated_minutes": 60,
      "prerequisites": [],
      "key_concepts": ["agent", "tool calling"]
    },
    {
      "title": "LangGraph Basics",
      "description": "Build graph workflows",
      "difficulty": "intermediate",
      "estimated_minutes": 75,
      "prerequisites": ["Agent Fundamentals"],
      "key_concepts": ["state graph", "nodes", "edges"]
    }
  ]
}"""


class FakeRetryLLMProvider:
    def __init__(self) -> None:
        self.calls = 0

    async def generate(self, *, system_prompt: str, user_prompt: str) -> str:
        _ = system_prompt
        _ = user_prompt
        self.calls += 1
        if self.calls == 1:
            return """{
  "title": "Agent Development Path",
  "description": "A practical roadmap",
  "nodes": [
    {
      "title": "Agent Fundamentals",
      "description": "Core concepts",
      "difficulty": "beginner",
      "estimated_minutes": 60,
      "prerequisites": [],
      "key_concepts": ["agent", "tool calling"]
    },
"""
        return """{
  "title": "Agent Development Path",
  "description": "A practical roadmap",
  "nodes": [
    {
      "title": "Agent Fundamentals",
      "description": "Core concepts",
      "difficulty": "beginner",
      "estimated_minutes": 60,
      "prerequisites": [],
      "key_concepts": ["agent", "tool calling"]
    },
    {
      "title": "LangGraph Basics",
      "description": "Build graph workflows",
      "difficulty": "intermediate",
      "estimated_minutes": 75,
      "prerequisites": ["Agent Fundamentals"],
      "key_concepts": ["state graph", "nodes", "edges"]
    }
  ]
}"""


def test_learning_path_workflow_generates_and_saves_nodes() -> None:
    now = SimpleNamespace()
    goal = SimpleNamespace(
        id=uuid4(),
        knowledge_base_id=uuid4(),
        goal_text="Learn Agent development",
        target_level="intermediate",
        duration_days=30,
        background="Python",
        created_at=now,
    )
    repository = FakeLearningRepository(goal)
    workflow = LearningPathGenerationWorkflow(
        learning_repository=repository,
        llm_provider=FakeLLMProvider(),
    )

    result = asyncio.run(workflow.run(object(), learning_goal_id=goal.id))

    assert result is not None
    assert result.title == "Agent Development Path"
    assert len(result.nodes) == 2
    assert len(repository.created_nodes) == 2
    assert repository.created_nodes[0]["order_index"] == 1
    assert repository.created_nodes[1]["order_index"] == 2


def test_learning_path_workflow_retries_when_json_is_truncated() -> None:
    now = SimpleNamespace()
    goal = SimpleNamespace(
        id=uuid4(),
        knowledge_base_id=uuid4(),
        goal_text="Learn Agent development",
        target_level="intermediate",
        duration_days=30,
        background="Python",
        created_at=now,
    )
    repository = FakeLearningRepository(goal)
    provider = FakeRetryLLMProvider()
    workflow = LearningPathGenerationWorkflow(
        learning_repository=repository,
        llm_provider=provider,
    )

    result = asyncio.run(workflow.run(object(), learning_goal_id=goal.id))

    assert result is not None
    assert result.title == "Agent Development Path"
    assert len(result.nodes) == 2
    assert provider.calls == 2
