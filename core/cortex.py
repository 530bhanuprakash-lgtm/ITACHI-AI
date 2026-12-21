"""CORTEX — Fast/Deep path routing, deterministic commands, and truthful briefings."""

from __future__ import annotations

import os
import re

from .config import ItachiConfig, collect_hardware_snapshot
from .discipline import evaluate_routine_window
from .guardian import Guardian
from .memory import MemoryStore
from .models import (
    CommandRequest,
    CommandResponse,
    MemoryCreate,
    TaskCreate,
    TaskState,
    new_id,
)
from .nexus import get_connectors_status

_REMEMBER_RE = re.compile(r"^(?:remember|note|save)\s+(?:that\s+)?(.+)$", re.I)
_TASK_RE = re.compile(r"^(?:add\s+task|create\s+task|todo|task)\s*[:\-]?\s*(.+)$", re.I)
_ADVANCED_RE = re.compile(r"\b(mangekyo|advanced\s+mode|deep\s+mode|complex|analyze\s+deeply)\b", re.I)
_CONSEQUENTIAL_RE = re.compile(
    r"\b(send\s+email|publish\s+video|delete\s+all|push\s+to\s+github|spend\s+money|buy\s+)\b", re.I
)


class Cortex:
    def __init__(self, config: ItachiConfig, memory: MemoryStore, guardian: Guardian) -> None:
        self.config = config
        self.memory = memory
        self.guardian = guardian

    def build_briefing(self) -> dict:
        hw = collect_hardware_snapshot(self.config.owner_timezone)
        routine = evaluate_routine_window(self.config)
        tasks = [t for t in self.memory.list_tasks(25) if t.state not in {TaskState.SUCCEEDED, TaskState.CANCELLED}]
        memories = self.memory.list_memories()[:5]
        connectors = get_connectors_status()
        connected_count = sum(1 for c in connectors if c["status"] not in {"unauthenticated", "local_git_only"})
        return {
            "greeting": f"{routine['date']} — {routine['local_time']} ({routine['timezone']})",
            "window": routine["window"],
            "allow_interrupt": routine["allow_proactive_interrupt"],
            "active_tasks_count": len(tasks),
            "top_tasks": [t.model_dump() for t in tasks[:3]],
            "recent_memories_count": len(memories),
            "connectors_authenticated": connected_count,
            "connectors_total": len(connectors),
            "hardware": hw.model_dump(),
            "provider_mode": "local_deterministic"
            if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))
            else "gemini_key_present_unverified",
        }

    def handle_command(self, req: CommandRequest) -> CommandResponse:
        cid = new_id("cor")
        text = req.text.strip()
        lower = text.lower()
        wants_advanced = req.request_advanced or bool(_ADVANCED_RE.search(text))
        has_advanced_provider = bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))

        # 1. Check consequential intents first
        if _CONSEQUENTIAL_RE.search(text):
            decision = self.guardian.evaluate(
                "send_email" if "email" in lower else "publish_video" if "publish" in lower else "spend_money",
                raw_text=text,
                untrusted_source=req.untrusted,
            )
            task = self.memory.create_task(
                TaskCreate(
                    objective=text,
                    trigger=req.source,
                    action_type="consequential",
                    untrusted_source=req.untrusted,
                ),
                correlation_id=cid,
                initial_state=TaskState.WAITING_FOR_APPROVAL if decision.decision == "require_approval" else TaskState.BLOCKED,
                approval_required=decision.decision == "require_approval",
            )
            self.memory.log_audit(
                cid, req.source, text, decision.decision, "command_gate", "guardian", task.state.value, decision.reason
            )
            return CommandResponse(
                correlation_id=cid,
                path="BLOCKED",
                optical_mode="original" if self.config.optical_theme == "original" else "standard",
                advanced_active=False,
                reply=decision.reason,
                task_id=task.task_id,
                provider_status="guardian_enforced",
                permission_decision=decision.decision,
            )

        # 2. Check untrusted prompt injection
        guard = self.guardian.evaluate("internal_task", raw_text=text, untrusted_source=req.untrusted)
        if guard.decision == "deny":
            self.memory.log_audit(cid, req.source, text, "deny", "prompt_guard", "cortex", "BLOCKED", guard.reason)
            return CommandResponse(
                correlation_id=cid,
                path="BLOCKED",
                optical_mode="original" if self.config.optical_theme == "original" else "standard",
                advanced_active=False,
                reply=guard.reason,
                provider_status="guardian_blocked",
                permission_decision="deny",
            )

        # 3. Deterministic FAST PATH: Remember / Save memory
        if m := _REMEMBER_RE.match(text):
            content = m.group(1).strip()
            mem = self.memory.add_memory(
                MemoryCreate(
                    entity_type="decision",
                    title=content[:80],
                    content=content,
                    source=req.source,
                    confirmation_status="confirmed",
                )
            )
            task = self.memory.create_task(
                TaskCreate(objective=f"Save memory: {content[:80]}", trigger=req.source, action_type="memory_save"),
                correlation_id=cid,
            )
            self.memory.transition_task(task.task_id, TaskState.PLANNED)
            self.memory.transition_task(task.task_id, TaskState.RUNNING)
            self.memory.transition_task(task.task_id, TaskState.VERIFYING)
            self.memory.transition_task(task.task_id, TaskState.SUCCEEDED, evidence=f"memory_id={mem.memory_id}")
            self.memory.log_audit(cid, req.source, text, "allow", "memory_save", mem.memory_id, "SUCCEEDED", mem.memory_id)
            return CommandResponse(
                correlation_id=cid,
                path="FAST_PATH",
                optical_mode="original" if self.config.optical_theme == "original" else "standard",
                advanced_active=False,
                reply=f"Saved confirmed memory ({mem.memory_id}): {mem.title}",
                task_id=task.task_id,
                provider_status="local_deterministic",
                evidence={"memory_id": mem.memory_id},
            )

        # 4. Deterministic FAST PATH: Create Task
        if m := _TASK_RE.match(text):
            objective = m.group(1).strip()
            task = self.memory.create_task(
                TaskCreate(objective=objective, trigger=req.source, action_type="internal_task"),
                correlation_id=cid,
            )
            self.memory.transition_task(task.task_id, TaskState.PLANNED, evidence="Task persisted to SQLite.")
            self.memory.log_audit(cid, req.source, text, "allow", "task_create", task.task_id, "PLANNED", task.task_id)
            return CommandResponse(
                correlation_id=cid,
                path="FAST_PATH",
                optical_mode="original" if self.config.optical_theme == "original" else "standard",
                advanced_active=False,
                reply=f"Planned task ({task.task_id}): {objective}",
                task_id=task.task_id,
                provider_status="local_deterministic",
                evidence={"task_id": task.task_id},
            )

        # 5. Deterministic FAST PATH: Status / Hardware / Briefing
        if any(k in lower for k in ["status", "briefing", "hardware", "ram", "disk", "time", "hello", "hi"]):
            brief = self.build_briefing()
            hw = brief["hardware"]
            reply = (
                f"{brief['greeting']}. Window: {brief['window']}. "
                f"RAM free: {hw['ram_free_gb']} / {hw['ram_total_gb']} GB ({hw['ram_percent']}% used). "
                f"Disk free: {hw['disk_free_gb']} GB. "
                f"Active tasks: {brief['active_tasks_count']}. "
                f"Authenticated connectors: {brief['connectors_authenticated']}/{brief['connectors_total']}."
            )
            self.memory.log_audit(cid, req.source, text, "allow", "briefing", "system", "SUCCEEDED", "local_telemetry")
            return CommandResponse(
                correlation_id=cid,
                path="FAST_PATH",
                optical_mode="original" if self.config.optical_theme == "original" else "standard",
                advanced_active=False,
                reply=reply,
                provider_status="local_deterministic",
                evidence=brief,
            )

        # 6. DEEP PATH / Advanced Mode request (truthful about provider availability)
        if wants_advanced:
            if has_advanced_provider:
                reply = (
                    "Advanced route requested. A Gemini API key is present in the environment, "
                    "but live model invocation is not yet enabled until quota and free-tier safety are verified."
                )
                status = "key_present_unverified"
            else:
                reply = (
                    "Mangekyo visual mode engaged as preview only. No authorized advanced cloud/local LLM "
                    "is configured under the INR 0 spending limit — set GEMINI_API_KEY to enable live reasoning."
                )
                status = "provider_unavailable"
            self.memory.log_audit(cid, req.source, text, "allow", "deep_route_check", "cortex", "DEGRADED", status)
            return CommandResponse(
                correlation_id=cid,
                path="DEEP_PATH",
                optical_mode="original" if self.config.optical_theme == "original" else "advanced",
                advanced_active=False,
                reply=reply,
                provider_status=status,
            )

        # 7. Honest fallback for open-ended queries without LLM
        self.memory.log_audit(cid, req.source, text, "allow", "unhandled_query", "cortex", "DEGRADED", "no_llm")
        return CommandResponse(
            correlation_id=cid,
            path="FAST_PATH",
            optical_mode="original" if self.config.optical_theme == "original" else "standard",
            advanced_active=False,
            reply=(
                "No LLM provider is configured yet (INR 0 spending limit). "
                "Try deterministic commands: 'status', 'briefing', 'remember <fact>', 'add task <objective>', or 'mangekyo'."
            ),
            provider_status="local_deterministic_no_llm",
        )
