from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.learning_repository import LearningRepository
from app.schemas.learning import LearningGoalCreate
from app.services.knowledge_base_service import knowledge_base_service
from app.workflows.learning_path_workflow import (
    LearningPathGenerationWorkflow,
    LearningPathWorkflowError,
)


class KnowledgeBaseNotFoundError(Exception):
    pass


class LearningGoalNotFoundError(Exception):
    pass


class LearningPathGenerationError(Exception):
    pass


class LearningPathNotFoundError(Exception):
    pass


class LearningPathService:
    def __init__(
        self,
        *,
        learning_repository: LearningRepository | None = None,
        workflow: LearningPathGenerationWorkflow | None = None,
    ) -> None:
        self.learning_repository = learning_repository or LearningRepository()
        self.workflow = workflow or LearningPathGenerationWorkflow(
            learning_repository=self.learning_repository
        )

    async def create_learning_goal(
        self,
        session: AsyncSession,
        knowledge_base_id: UUID,
        payload: LearningGoalCreate,
    ):
        kb = await knowledge_base_service.get_knowledge_base(session, knowledge_base_id)
        if kb is None:
            raise KnowledgeBaseNotFoundError("Knowledge base not found")
        return await self.learning_repository.create_learning_goal(
            session,
            knowledge_base_id=knowledge_base_id,
            goal_text=payload.goal_text,
            target_level=payload.target_level,
            duration_days=payload.duration_days,
            background=payload.background,
        )

    async def generate_learning_path(
        self,
        session: AsyncSession,
        learning_goal_id: UUID,
    ):
        learning_goal = await self.learning_repository.get_learning_goal_by_id(
            session, learning_goal_id
        )
        if learning_goal is None:
            raise LearningGoalNotFoundError("Learning goal not found")

        try:
            return await self.workflow.run(session, learning_goal_id=learning_goal_id)
        except LearningPathWorkflowError as exc:
            raise LearningPathGenerationError(str(exc)) from exc

    async def get_learning_path(
        self,
        session: AsyncSession,
        learning_path_id: UUID,
    ):
        learning_path = await self.learning_repository.get_learning_path_by_id(
            session, learning_path_id
        )
        if learning_path is None:
            raise LearningPathNotFoundError("Learning path not found")
        return learning_path


learning_path_service = LearningPathService()

