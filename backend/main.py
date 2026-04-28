from contextlib import asynccontextmanager

from google import genai
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes_hitl import router as hitl_router
from api.routes_triage import router as triage_router
from config import get_settings
from integrations.github_client import GitHubClient
from workflow.hitl_store import HITLStore


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()

    app.state.gemini_client = genai.Client(api_key=settings.gemini_api_key)
    app.state.github_client = GitHubClient(
        token=settings.github_token,
        repo=settings.github_repo,
    )
    app.state.hitl_store = HITLStore()
    app.state.job_store: dict = {}
    app.state.event_queues: dict = {}

    yield

    await app.state.github_client.close()


app = FastAPI(
    title="Agentic Triage System",
    description="Smart workflow for classifying and routing user inquiries",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://client:8501"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(triage_router)
app.include_router(hitl_router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
