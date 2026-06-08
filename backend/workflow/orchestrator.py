from collections.abc import AsyncGenerator
from typing import Optional

from google import genai

from config import Settings
from integrations.github_client import GitHubAPIError, GitHubClient
from models.triage import (
    Category,
    EvaluatorVerdict,
    HITLDecision,
    JobStatus,
    SSEEvent,
    TriageJob,
)
from nodes.evaluator_node import EvaluatorException, run_evaluator
from nodes.hitl_node import run_hitl
from nodes.router_node import RouterException, run_router
from nodes.worker_node import WorkerException, run_worker
from workflow.hitl_store import HITLStore, HITLTimeoutError


def run_triage_workflow(
    job: TriageJob,
    client: genai.Client,
    hitl_store: HITLStore,
    github_client: GitHubClient,
    settings: Settings,
    rag_system=None,
) -> AsyncGenerator[SSEEvent, None]:
    return _workflow_generator(job, client, hitl_store, github_client, settings, rag_system)


async def _workflow_generator(
    job: TriageJob,
    client: genai.Client,
    hitl_store: HITLStore,
    github_client: GitHubClient,
    settings: Settings,
    rag_system=None,
) -> AsyncGenerator[SSEEvent, None]:

    def evt(node, status, payload=None) -> SSEEvent:
        return SSEEvent(job_id=job.job_id, node=node, status=status, payload=payload)

    # ── Node 1: Router ───────────────────────────────────────────────────────
    yield evt("Router", "started")
    try:
        router_output = await run_router(job, client, model=settings.gemini_model)
    except RouterException as e:
        job.status = JobStatus.FAILED
        job.error = str(e)
        yield evt("Router", "error", {"error": str(e)})
        yield evt("Orchestrator", "error", {"reason": "router_failed"})
        return

    yield evt("Router", "done", {
        "category": router_output.category.value,
        "confidence": router_output.confidence,
        "requires_hitl": router_output.requires_hitl,
        "is_injection": router_output.is_injection,
    })

    # ── Early exits ──────────────────────────────────────────────────────────
    if router_output.is_injection:
        job.status = JobStatus.SECURITY_BLOCKED
        yield evt("Orchestrator", "error", {"reason": "security_blocked"})
        return

    if router_output.category == Category.SPAM:
        job.status = JobStatus.SPAM_BLOCKED
        yield evt("Orchestrator", "done", {"reason": "spam_blocked"})
        return

    # ── Node 1.5: RAG ────────────────────────────────────────────────────────
    if rag_system is not None:
        yield evt("RAG", "started")
        from nodes.rag_node_adapter import run_rag_node
        rag_chunks = await run_rag_node(job, rag_system)
        yield evt("RAG", "done", {
            "chunks_retrieved": len(rag_chunks),
            "sources": [c.get("source") for c in rag_chunks],
        })

    # ── Nodes 2+3: Worker → Evaluator retry loop ─────────────────────────────
    evaluator_feedback: Optional[str] = None

    for attempt in range(settings.max_worker_retries):
        job.retry_count = attempt

        yield evt("Worker", "started")
        try:
            worker_output = await run_worker(job, client, settings.gemini_model, evaluator_feedback)
        except WorkerException as e:
            job.status = JobStatus.FAILED
            job.error = str(e)
            yield evt("Worker", "error", {"error": str(e)})
            yield evt("Orchestrator", "error", {"reason": "worker_failed"})
            return

        yield evt("Worker", "done", {
            "content_type": worker_output.content_type,
            "worker_version": worker_output.worker_version,
        })

        yield evt("Evaluator", "started")
        try:
            evaluator_output = await run_evaluator(job, client, model=settings.gemini_model)
        except EvaluatorException:
            evaluator_feedback = None
            continue

        yield evt("Evaluator", "done", {
            "verdict": evaluator_output.verdict.value,
            "score": evaluator_output.score,
        })

        if evaluator_output.verdict == EvaluatorVerdict.PASS:
            break

        if evaluator_output.verdict == EvaluatorVerdict.RETRY:
            evaluator_feedback = evaluator_output.feedback
            yield evt("Evaluator", "retry", {
                "score": evaluator_output.score,
                "feedback": evaluator_output.feedback,
                "retry_count": attempt + 1,
                "issues": evaluator_output.issues,
            })
            continue

        if evaluator_output.verdict == EvaluatorVerdict.REJECT:
            job.status = JobStatus.FAILED
            job.error = "Evaluator rejected the response"
            yield evt("Orchestrator", "error", {"reason": "evaluator_rejected"})
            return
    else:
        job.status = JobStatus.FAILED
        job.error = f"Max retries ({settings.max_worker_retries}) exceeded"
        yield evt("Orchestrator", "error", {"reason": "max_retries_exceeded"})
        return

    # ── Node 4: HITL (conditional) ───────────────────────────────────────────
    if router_output.requires_hitl or router_output.category == Category.URGENT:
        yield evt("HITL", "waiting", {
            "reason": (
                "urgent category"
                if router_output.category == Category.URGENT
                else "low confidence or flagged for review"
            )
        })
        try:
            hitl_resolution = await run_hitl(job, hitl_store)
        except HITLTimeoutError:
            job.status = JobStatus.FAILED
            yield evt("HITL", "error", {"reason": "timeout"})
            yield evt("Orchestrator", "error", {"reason": "hitl_timeout"})
            return

        yield evt("HITL", "done", {
            "decision": hitl_resolution.decision.value,
            "comment": hitl_resolution.comment,
        })

        if hitl_resolution.decision == HITLDecision.REJECTED:
            job.status = JobStatus.FAILED
            yield evt("Orchestrator", "done", {"reason": "hitl_rejected"})
            return

    # ── GitHub issue creation (conditional) ──────────────────────────────────
    if (
        job.worker_output
        and job.worker_output.content_type == "github_issue"
        and job.worker_output.github_issue
    ):
        try:
            created = await github_client.create_issue(job.worker_output.github_issue)
            job.github_issue_url = created.html_url
        except GitHubAPIError as e:
            job.error = f"GitHub issue creation failed: {e}"

    # ── Finalize ─────────────────────────────────────────────────────────────
    job.status = JobStatus.COMPLETE
    job.final_response = _build_final_response(job)

    yield evt("Orchestrator", "done", {
        "final_response": job.final_response,
        "github_issue_url": job.github_issue_url,
    })


def _build_final_response(job: TriageJob) -> str:
    if job.worker_output is None:
        return "Your request has been processed."

    if job.worker_output.content_type == "text_reply" and job.worker_output.text_reply:
        return job.worker_output.text_reply

    if job.worker_output.content_type == "github_issue":
        if job.github_issue_url:
            return f"A bug report has been filed: {job.github_issue_url}"
        title = (
            job.worker_output.github_issue.title
            if job.worker_output.github_issue
            else "your issue"
        )
        return f"A bug report has been created for: {title}"

    return "Your request has been processed."


def sse_encode(event: SSEEvent) -> str:
    return f"data: {event.model_dump_json()}\n\n"
