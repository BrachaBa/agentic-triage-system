import asyncio
from dataclasses import dataclass, field
from typing import Optional

from models.triage import HITLResolution


class HITLTimeoutError(Exception):
    pass


class HITLAlreadyResolvedError(Exception):
    pass


class HITLNotFoundError(Exception):
    pass


@dataclass
class PendingHITL:
    event: asyncio.Event = field(default_factory=asyncio.Event)
    resolution: Optional[HITLResolution] = None


class HITLStore:
    def __init__(self):
        self._pending: dict[str, PendingHITL] = {}

    def register(self, job_id: str) -> None:
        self._pending[job_id] = PendingHITL()

    async def wait_for_decision(
        self, job_id: str, timeout: float = 300.0
    ) -> HITLResolution:
        pending = self._pending.get(job_id)
        if pending is None:
            raise HITLNotFoundError(f"No pending HITL for job {job_id}")

        try:
            await asyncio.wait_for(pending.event.wait(), timeout=timeout)
        except asyncio.TimeoutError:
            raise HITLTimeoutError(f"HITL timed out for job {job_id}")

        return pending.resolution  # type: ignore[return-value]

    def resolve(self, job_id: str, resolution: HITLResolution) -> None:
        pending = self._pending.get(job_id)
        if pending is None:
            raise HITLNotFoundError(f"No pending HITL for job {job_id}")
        if pending.event.is_set():
            raise HITLAlreadyResolvedError(f"Job {job_id} already resolved")

        pending.resolution = resolution
        pending.event.set()

    def cleanup(self, job_id: str) -> None:
        self._pending.pop(job_id, None)

    def list_pending(self) -> list[str]:
        return [jid for jid, p in self._pending.items() if not p.event.is_set()]
