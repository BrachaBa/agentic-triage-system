from fastapi import APIRouter, HTTPException, Request

from models.triage import (
    HITLApproveRequest,
    HITLDecision,
    HITLRejectRequest,
    HITLResolution,
)
from workflow.hitl_store import HITLAlreadyResolvedError, HITLNotFoundError

router = APIRouter(prefix="/hitl", tags=["hitl"])


@router.post("/{job_id}/approve", response_model=HITLResolution)
async def approve_hitl(
    job_id: str,
    body: HITLApproveRequest,
    request: Request,
) -> HITLResolution:
    hitl_store = request.app.state.hitl_store
    resolution = HITLResolution(decision=HITLDecision.APPROVED, comment=body.comment)

    try:
        hitl_store.resolve(job_id, resolution)
    except HITLNotFoundError:
        raise HTTPException(status_code=404, detail=f"No pending HITL for job {job_id}")
    except HITLAlreadyResolvedError:
        raise HTTPException(status_code=409, detail=f"Job {job_id} already resolved")

    return resolution


@router.post("/{job_id}/reject", response_model=HITLResolution)
async def reject_hitl(
    job_id: str,
    body: HITLRejectRequest,
    request: Request,
) -> HITLResolution:
    hitl_store = request.app.state.hitl_store
    resolution = HITLResolution(decision=HITLDecision.REJECTED, comment=body.comment)

    try:
        hitl_store.resolve(job_id, resolution)
    except HITLNotFoundError:
        raise HTTPException(status_code=404, detail=f"No pending HITL for job {job_id}")
    except HITLAlreadyResolvedError:
        raise HTTPException(status_code=409, detail=f"Job {job_id} already resolved")

    return resolution


@router.get("/pending", response_model=list[str])
async def list_pending_hitl(request: Request) -> list[str]:
    return request.app.state.hitl_store.list_pending()
