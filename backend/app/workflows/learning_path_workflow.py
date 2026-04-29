import json
from collections.abc import Callable
from typing import TypedDict
from uuid import UUID

from langgraph.graph import END, START, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.learning_repository import LearningRepository
from app.services.learning_path_prompt_builder import (
    LEARNING_PATH_SYSTEM_PROMPT,
    build_learning_path_json_repair_prompt,
    build_learning_path_user_prompt,
)
from app.services.llm_provider import (
    LLMProvider,
    LLMProviderConfigError,
    LLMProviderError,
    build_llm_provider,
)


class LearningPathWorkflowError(Exception):
    pass


class LearningPathWorkflowState(TypedDict, total=False):
    session: AsyncSession
    learning_goal_id: UUID
    goal: object
    generated_plan: dict
    learning_path: object
    error: str


class LearningPathGenerationWorkflow:
    def __init__(
        self,
        *,
        learning_repository: LearningRepository | None = None,
        llm_provider: LLMProvider | None = None,
        llm_provider_factory: Callable[[], LLMProvider] | None = None,
    ) -> None:
        self.learning_repository = learning_repository or LearningRepository()
        self.llm_provider = llm_provider
        self.llm_provider_factory = llm_provider_factory or build_llm_provider
        self.graph = self._build_graph()

    async def run(
        self,
        session: AsyncSession,
        *,
        learning_goal_id: UUID,
    ):
        initial_state: LearningPathWorkflowState = {
            "session": session,
            "learning_goal_id": learning_goal_id,
        }
        result = await self.graph.ainvoke(initial_state)
        if result.get("error"):
            raise LearningPathWorkflowError(result["error"])
        return result.get("learning_path")

    def _build_graph(self):
        graph_builder = StateGraph(LearningPathWorkflowState)
        graph_builder.add_node("load_goal", self._load_goal)
        graph_builder.add_node("generate_plan", self._generate_plan)
        graph_builder.add_node("save_path", self._save_path)
        graph_builder.add_node("pass_error", self._pass_error)

        graph_builder.add_edge(START, "load_goal")
        graph_builder.add_conditional_edges(
            "load_goal",
            self._route_on_error,
            {"next": "generate_plan", "error": "pass_error"},
        )
        graph_builder.add_conditional_edges(
            "generate_plan",
            self._route_on_error,
            {"next": "save_path", "error": "pass_error"},
        )
        graph_builder.add_conditional_edges(
            "save_path",
            self._route_on_error,
            {"next": END, "error": "pass_error"},
        )
        graph_builder.add_edge("pass_error", END)
        return graph_builder.compile()

    async def _load_goal(self, state: LearningPathWorkflowState) -> LearningPathWorkflowState:
        goal = await self.learning_repository.get_learning_goal_by_id(
            state["session"], state["learning_goal_id"]
        )
        if goal is None:
            return {"error": "Learning goal not found"}
        return {"goal": goal}

    async def _generate_plan(
        self, state: LearningPathWorkflowState
    ) -> LearningPathWorkflowState:
        goal = state["goal"]
        prompt = build_learning_path_user_prompt(
            goal_text=getattr(goal, "goal_text", ""),
            target_level=getattr(goal, "target_level", None),
            duration_days=getattr(goal, "duration_days", None),
            background=getattr(goal, "background", None),
        )
        try:
            provider = self._get_provider()
            parsed = await self._generate_and_parse_plan(provider=provider, prompt=prompt)
        except (LLMProviderConfigError, LLMProviderError, ValueError) as exc:
            return {"error": str(exc)}
        return {"generated_plan": parsed}

    async def _save_path(self, state: LearningPathWorkflowState) -> LearningPathWorkflowState:
        goal = state["goal"]
        plan = state["generated_plan"]
        nodes = plan.get("nodes", [])
        if not nodes:
            return {"error": "Generated learning path contains no nodes."}

        normalized_nodes = []
        for index, node in enumerate(nodes, start=1):
            normalized_nodes.append(
                {
                    "title": node.get("title", f"Step {index}"),
                    "description": node.get("description"),
                    "order_index": index,
                    "difficulty": node.get("difficulty"),
                    "estimated_minutes": node.get("estimated_minutes"),
                    "prerequisites": node.get("prerequisites", []),
                    "key_concepts": node.get("key_concepts", []),
                }
            )

        learning_path = await self.learning_repository.create_learning_path_with_nodes(
            state["session"],
            knowledge_base_id=getattr(goal, "knowledge_base_id"),
            learning_goal_id=getattr(goal, "id"),
            title=plan.get("title") or "Generated Learning Path",
            description=plan.get("description"),
            nodes=normalized_nodes,
            status="ready",
        )
        return {"learning_path": learning_path}

    async def _pass_error(self, state: LearningPathWorkflowState) -> LearningPathWorkflowState:
        return {"error": state.get("error", "Unknown learning path workflow error")}

    @staticmethod
    def _route_on_error(state: LearningPathWorkflowState) -> str:
        if state.get("error"):
            return "error"
        return "next"

    @staticmethod
    def _parse_plan_json(raw: str) -> dict:
        text = raw.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            text = "\n".join(lines).strip()

        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start : end + 1]

        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            raise ValueError("Learning path response must be a JSON object.")
        if not isinstance(parsed.get("nodes"), list):
            raise ValueError("Learning path response missing nodes list.")
        return parsed

    async def _generate_and_parse_plan(self, *, provider: LLMProvider, prompt: str) -> dict:
        raw = await provider.generate(
            system_prompt=LEARNING_PATH_SYSTEM_PROMPT,
            user_prompt=prompt,
        )
        try:
            return self._parse_plan_json(raw)
        except ValueError:
            repair_prompt = build_learning_path_json_repair_prompt(
                invalid_response=raw[:8000]
            )
            repaired = await provider.generate(
                system_prompt=LEARNING_PATH_SYSTEM_PROMPT,
                user_prompt=repair_prompt,
            )
            return self._parse_plan_json(repaired)

    def _get_provider(self) -> LLMProvider:
        if self.llm_provider is None:
            self.llm_provider = self.llm_provider_factory()
        return self.llm_provider
