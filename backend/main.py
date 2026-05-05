import ssl
from contextlib import asynccontextmanager

import httpx
from google import genai
from google.genai import types
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes_hitl import router as hitl_router
from api.routes_triage import router as triage_router
from config import get_settings
from integrations.github_client import GitHubClient
from workflow.hitl_store import HITLStore


def _make_ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()

    ssl_ctx = _make_ssl_context()
    async_client = httpx.AsyncClient(verify=False)
    app.state.gemini_client = genai.Client(
        api_key=settings.gemini_api_key,
        http_options=types.HttpOptions(httpxAsyncClient=async_client),
    )
    app.state.github_client = GitHubClient(
        token=settings.github_token,
        repo=settings.github_repo,
    )
    app.state.hitl_store = HITLStore()
    app.state.job_store: dict = {}
    app.state.event_queues: dict = {}

    yield

    await app.state.github_client.close()
    await async_client.aclose()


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
