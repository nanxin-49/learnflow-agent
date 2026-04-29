from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from api.chat import router as chat_router
from api.documents import router as documents_router
from api.memories import router as memories_router
from api.conversations import router as conversations_router
from api.research_tasks import router as research_tasks_router
from api.knowledge_sources import router as knowledge_sources_router
from api.reports import router as reports_router
from api.followups import router as followups_router
from core.database import init_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    yield
    # Shutdown

app = FastAPI(title="ResearchFlow Agent API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "http://127.0.0.1:3000", "http://127.0.0.1:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
    max_age=86400,
)

app.include_router(chat_router)
app.include_router(documents_router)
app.include_router(memories_router)
app.include_router(conversations_router)
app.include_router(research_tasks_router)
app.include_router(knowledge_sources_router)
app.include_router(reports_router)
app.include_router(followups_router)

@app.get("/")
async def root():
    return {"message": "ResearchFlow Agent API"}

@app.get("/health")
async def health():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
