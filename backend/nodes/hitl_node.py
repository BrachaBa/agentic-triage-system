from models.triage import HITLResolution, JobStatus, TriageJob
from workflow.hitl_store import HITLStore, HITLTimeoutError


class HITLException(Exception):
    pass


async def run_hitl(
    job: TriageJob,
    hitl_store: HITLStore,
    timeout: float = 300.0,
) -> HITLResolution:
    job.status = JobStatus.AWAITING_HITL
    hitl_store.register(job.job_id)

    try:
        resolution = await hitl_store.wait_for_decision(job.job_id, timeout=timeout)
    except HITLTimeoutError:
        hitl_store.cleanup(job.job_id)
        job.status = JobStatus.FAILED
        job.error = "HITL timed out — no human decision within the allowed window"
        raise

    hitl_store.cleanup(job.job_id)
    job.hitl_resolution = resolution
    return resolution
