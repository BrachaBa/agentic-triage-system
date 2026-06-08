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
from dotenv import load_dotenv
load_dotenv()

import logging
logger = logging.getLogger(__name__)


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

    # ── RAG system (optional) ─────────────────────────────────────────────────
    if settings.rag_enabled:
        try:
            from pathlib import Path
            from rag.store import ingest_data

            data_dir = Path(settings.rag_data_dir)
            docs = [
                {"source": p.name, "text": p.read_text(encoding="utf-8")}
                for p in sorted(data_dir.glob("*.md"))
            ]
            if docs:
                rag = ingest_data(
                    docs,
                    app.state.gemini_client,
                    collection_name=settings.rag_collection_name,
                    persist_dir=settings.rag_chroma_dir,
                )
                rag.k = settings.rag_k
                app.state.rag_system = rag
                logger.info("RAG system ready (%d chunks)", rag.collection.count())
            else:
                logger.warning("RAG enabled but no .md files found in %s", data_dir)
        except Exception as exc:
            logger.error("RAG initialisation failed: %s", exc, exc_info=True)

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
