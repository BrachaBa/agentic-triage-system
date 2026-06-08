from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Literal, Optional
from uuid import uuid4

from pydantic import BaseModel, Field

from .github import GitHubIssuePayload


class Category(str, Enum):
    SUPPORT = "support"
    BUG = "bug"
    INQUIRY = "inquiry"
    SPAM = "spam"
    URGENT = "urgent"


class RouterOutput(BaseModel):
    category: Category
    confidence: float = Field(ge=0.0, le=1.0)
    requires_hitl: bool
    reasoning: str
    is_injection: bool = False


class WorkerOutput(BaseModel):
    content_type: Literal["text_reply", "github_issue"]
    text_reply: Optional[str] = None
    github_issue: Optional[GitHubIssuePayload] = None
    worker_version: int = 1


class EvaluatorVerdict(str, Enum):
    PASS = "pass"
    RETRY = "retry"
    REJECT = "reject"


class EvaluatorOutput(BaseModel):
    verdict: EvaluatorVerdict
    score: float = Field(ge=0.0, le=1.0)
    feedback: Optional[str] = None
    issues: list[str] = []


class HITLDecision(str, Enum):
    APPROVED = "approved"
    REJECTED = "rejected"


class HITLResolution(BaseModel):
    decision: HITLDecision
    comment: Optional[str] = None
    resolved_by: str = "human"
    resolved_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class JobStatus(str, Enum):
    PENDING = "pending"
    ROUTING = "routing"
    WORKING = "working"
    EVALUATING = "evaluating"
    AWAITING_HITL = "awaiting_hitl"
    COMPLETE = "complete"
    FAILED = "failed"
    SPAM_BLOCKED = "spam_blocked"
    SECURITY_BLOCKED = "security_blocked"


class TriageJob(BaseModel):
    job_id: str = Field(default_factory=lambda: str(uuid4()))
    raw_input: str
    status: JobStatus = JobStatus.PENDING
    router_output: Optional[RouterOutput] = None
    worker_output: Optional[WorkerOutput] = None
    evaluator_output: Optional[EvaluatorOutput] = None
    hitl_resolution: Optional[HITLResolution] = None
    retry_count: int = 0
    final_response: Optional[str] = None
    github_issue_url: Optional[str] = None
    error: Optional[str] = None
    rag_context: Optional[list[dict]] = None


class SSEEvent(BaseModel):
    job_id: str
    node: Literal["Router", "Worker", "Evaluator", "HITL", "Orchestrator", "RAG"]
    status: Literal["started", "done", "retry", "waiting", "error"]
    payload: Optional[dict] = None


class TriageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    user_id: Optional[str] = None


class TriageResponse(BaseModel):
    job_id: str
    stream_url: str


class HITLApproveRequest(BaseModel):
    comment: Optional[str] = None


class HITLRejectRequest(BaseModel):
    comment: Optional[str] = None
