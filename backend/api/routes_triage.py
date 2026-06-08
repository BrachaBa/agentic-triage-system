import asyncio

from google import genai
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from config import Settings, get_settings
from integrations.github_client import GitHubClient
from models.triage import SSEEvent, TriageJob, TriageRequest, TriageResponse
from workflow.hitl_store import HITLStore
from workflow.orchestrator import run_triage_workflow, sse_encode

router = APIRouter(prefix="/triage", tags=["triage"])


async def _run_workflow_and_queue(
    job: TriageJob,
    queue: asyncio.Queue,
    gemini_client: genai.Client,
    hitl_store: HITLStore,
    github_client: GitHubClient,
    settings: Settings,
    rag_system=None,
) -> None:
    try:
        generator = run_triage_workflow(
            job, gemini_client, hitl_store, github_client, settings, rag_system
        )
        async for event in generator:
            await queue.put(event)
    except Exception as e:
        await queue.put(
            SSEEvent(
                job_id=job.job_id,
                node="Orchestrator",
                status="error",
                payload={"reason": str(e)},
            )
        )
    finally:
        await queue.put(None)  # sentinel — signals stream end


@router.post("/submit", response_model=TriageResponse)
async def submit_triage(
    body: TriageRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    settings: Settings = Depends(get_settings),
) -> TriageResponse:
    job = TriageJob(raw_input=body.message)
    queue: asyncio.Queue = asyncio.Queue()

    request.app.state.job_store[job.job_id] = job
    request.app.state.event_queues[job.job_id] = queue

    background_tasks.add_task(
        _run_workflow_and_queue,
        job,
        queue,
        request.app.state.gemini_client,
        request.app.state.hitl_store,
        request.app.state.github_client,
        settings,
        getattr(request.app.state, "rag_system", None),
    )

    return TriageResponse(
        job_id=job.job_id,
        stream_url=f"/triage/stream/{job.job_id}",
    )


@router.get("/stream/{job_id}")
async def stream_triage(job_id: str, request: Request) -> StreamingResponse:
    queue: asyncio.Queue | None = request.app.state.event_queues.get(job_id)
    if queue is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    async def event_generator():
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=15.0)
            except asyncio.TimeoutError:
                yield ": keep-alive\n\n"
                continue

            if event is None:
                break

            yield sse_encode(event)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/jobs/{job_id}", response_model=TriageJob)
async def get_job_status(job_id: str, request: Request) -> TriageJob:
    job = request.app.state.job_store.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    return job
