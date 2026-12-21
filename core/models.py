"""Typed contracts and explicit task state machine for ITACHI modules."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:12]}"


class TaskState(str, Enum):
    QUEUED = "QUEUED"
    PLANNED = "PLANNED"
    WAITING_FOR_APPROVAL = "WAITING_FOR_APPROVAL"
    RUNNING = "RUNNING"
    VERIFYING = "VERIFYING"
    SUCCEEDED = "SUCCEEDED"
    BLOCKED = "BLOCKED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


ALLOWED_TRANSITIONS: dict[TaskState, set[TaskState]] = {
    TaskState.QUEUED: {TaskState.PLANNED, TaskState.WAITING_FOR_APPROVAL, TaskState.BLOCKED, TaskState.CANCELLED},
    TaskState.PLANNED: {TaskState.WAITING_FOR_APPROVAL, TaskState.RUNNING, TaskState.BLOCKED, TaskState.CANCELLED},
    TaskState.WAITING_FOR_APPROVAL: {TaskState.RUNNING, TaskState.CANCELLED, TaskState.BLOCKED},
    TaskState.RUNNING: {TaskState.VERIFYING, TaskState.FAILED, TaskState.CANCELLED, TaskState.BLOCKED},
    TaskState.VERIFYING: {TaskState.SUCCEEDED, TaskState.FAILED, TaskState.CANCELLED},
    TaskState.BLOCKED: {TaskState.QUEUED, TaskState.PLANNED, TaskState.CANCELLED},
    TaskState.SUCCEEDED: set(),
    TaskState.FAILED: {TaskState.QUEUED},
    TaskState.CANCELLED: set(),
}


class TaskCreate(BaseModel):
    objective: str = Field(min_length=1, max_length=500)
    trigger: str = "user"
    priority: Literal["low", "normal", "high", "critical"] = "normal"
    action_type: str = "internal_task"
    target: str = ""
    cost_estimate_inr: float = Field(default=0.0, ge=0.0)
    untrusted_source: bool = False
    verification_method: str = "state_check"


class TaskRecord(BaseModel):
    task_id: str
    correlation_id: str
    objective: str
    trigger: str
    owner: str = "owner"
    priority: str
    state: TaskState
    action_type: str
    target: str
    cost_estimate_inr: float = 0.0
    approval_required: bool = False
    verification_method: str = "state_check"
    result_evidence: str = ""
    error: str = ""
    created_at: str
    updated_at: str


class MemoryCreate(BaseModel):
    entity_type: Literal[
        "project", "video", "sponsor", "person", "decision", "commitment", "preference", "payment", "file", "note"
    ] = "note"
    title: str = Field(min_length=1, max_length=240)
    content: str = Field(min_length=1, max_length=4000)
    source: str = "owner"
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    confirmation_status: Literal["confirmed", "suggested", "estimate", "unverified"] = "confirmed"
    tags: list[str] = Field(default_factory=list)


class MemoryRecord(MemoryCreate):
    memory_id: str
    superseded_by: str | None = None
    created_at: str
    updated_at: str


class CommandRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    source: str = "desktop_ui"
    untrusted: bool = False
    request_advanced: bool = False


class CommandResponse(BaseModel):
    correlation_id: str
    path: Literal["FAST_PATH", "DEEP_PATH", "BLOCKED"]
    optical_mode: Literal["standard", "advanced", "original"]
    advanced_active: bool
    reply: str
    task_id: str | None = None
    provider_status: str
    evidence: dict[str, Any] = Field(default_factory=dict)
    permission_decision: str = "allow"


class ContentItemCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    stage: Literal[
        "IDEA", "RESEARCH", "SCRIPT", "RECORDING", "EDITING",
        "THUMBNAIL", "SEO", "APPROVAL", "SCHEDULED", "PUBLISHED", "ANALYSIS"
    ] = "IDEA"
    sponsor: str = ""
    due_date: str = ""
    notes: str = ""


class ContentItemRecord(ContentItemCreate):
    item_id: str
    updated_at: str
