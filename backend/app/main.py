from app.api.routes.documents import router as documents_router
from fastapi import FastAPI

from app.api.routes.health import router as health_router
from app.api.routes.knowledge_bases import router as knowledge_bases_router
from app.api.routes.learning_paths import router as learning_paths_router
from app.api.routes.lessons import router as lessons_router
from app.api.routes.qa import router as qa_router
from app.api.routes.quizzes import router as quizzes_router
from app.api.routes.search import router as search_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="LearnFlow Agent API",
        description="Backend API for LearnFlow Agent",
        version="0.1.0",
    )
    app.include_router(health_router)
    app.include_router(knowledge_bases_router)
    app.include_router(documents_router)
    app.include_router(learning_paths_router)
    app.include_router(lessons_router)
    app.include_router(quizzes_router)
    app.include_router(search_router)
    app.include_router(qa_router)
    return app


app = create_app()
