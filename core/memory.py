"""MEMORY — Durable SQLite (WAL) store for memory records, tasks, creator pipeline, and audit logs."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from .guardian import redact_secrets
from .models import (
    ALLOWED_TRANSITIONS,
    ContentItemCreate,
    ContentItemRecord,
    MemoryCreate,
    MemoryRecord,
    TaskCreate,
    TaskRecord,
    TaskState,
    new_id,
    utc_now_iso,
)


class MemoryStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    memory_id TEXT PRIMARY KEY,
                    entity_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    source TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    confirmation_status TEXT NOT NULL,
                    tags_json TEXT NOT NULL,
                    superseded_by TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    correlation_id TEXT NOT NULL,
                    objective TEXT NOT NULL,
                    trigger TEXT NOT NULL,
                    owner TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    state TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    target TEXT NOT NULL,
                    cost_estimate_inr REAL NOT NULL,
                    approval_required INTEGER NOT NULL,
                    verification_method TEXT NOT NULL,
                    result_evidence TEXT NOT NULL,
                    error TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS audit_log (
                    audit_id TEXT PRIMARY KEY,
                    correlation_id TEXT NOT NULL,
                    trigger TEXT NOT NULL,
                    objective TEXT NOT NULL,
                    permission_decision TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    target TEXT NOT NULL,
                    result TEXT NOT NULL,
                    evidence TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS content_pipeline (
                    item_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    sponsor TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    notes TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )

    # --- Settings ---
    def save_settings(self, data: dict[str, Any]) -> None:
        now = utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO settings(key, value_json, updated_at) VALUES(?, ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json, updated_at=excluded.updated_at",
                ("config", json.dumps(data), now),
            )

    def load_settings(self) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT value_json FROM settings WHERE key='config'").fetchone()
            return json.loads(row["value_json"]) if row else None

    # --- Memory CRUD & Correction ---
    def add_memory(self, payload: MemoryCreate) -> MemoryRecord:
        mid = new_id("mem")
        now = utc_now_iso()
        record = MemoryRecord(
            memory_id=mid,
            entity_type=payload.entity_type,
            title=redact_secrets(payload.title),
            content=redact_secrets(payload.content),
            source=payload.source,
            confidence=payload.confidence,
            confirmation_status=payload.confirmation_status,
            tags=payload.tags,
            superseded_by=None,
            created_at=now,
            updated_at=now,
        )
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO memories(memory_id, entity_type, title, content, source, confidence,
                    confirmation_status, tags_json, superseded_by, created_at, updated_at)
                VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.memory_id,
                    record.entity_type,
                    record.title,
                    record.content,
                    record.source,
                    record.confidence,
                    record.confirmation_status,
                    json.dumps(record.tags),
                    record.superseded_by,
                    record.created_at,
                    record.updated_at,
                ),
            )
        return record

    def correct_memory(self, old_memory_id: str, replacement: MemoryCreate) -> MemoryRecord | None:
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT memory_id FROM memories WHERE memory_id=?", (old_memory_id,)
            ).fetchone()
            if not existing:
                return None
        new_rec = self.add_memory(replacement)
        now = utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                "UPDATE memories SET superseded_by=?, updated_at=? WHERE memory_id=?",
                (new_rec.memory_id, now, old_memory_id),
            )
        return new_rec

    def list_memories(self, include_superseded: bool = False, query: str = "") -> list[MemoryRecord]:
        sql = "SELECT * FROM memories WHERE 1=1"
        params: list[Any] = []
        if not include_superseded:
            sql += " AND superseded_by IS NULL"
        if query:
            sql += " AND (LOWER(title) LIKE ? OR LOWER(content) LIKE ? OR LOWER(tags_json) LIKE ?)"
            q = f"%{query.lower()}%"
            params.extend([q, q, q])
        sql += " ORDER BY updated_at DESC"
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [
            MemoryRecord(
                memory_id=r["memory_id"],
                entity_type=r["entity_type"],
                title=r["title"],
                content=r["content"],
                source=r["source"],
                confidence=r["confidence"],
                confirmation_status=r["confirmation_status"],
                tags=json.loads(r["tags_json"]),
                superseded_by=r["superseded_by"],
                created_at=r["created_at"],
                updated_at=r["updated_at"],
            )
            for r in rows
        ]

    def delete_memory(self, memory_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM memories WHERE memory_id=?", (memory_id,))
            return cur.rowcount > 0

    def export_all_memories(self) -> list[dict[str, Any]]:
        return [m.model_dump() for m in self.list_memories(include_superseded=True)]

    # --- Tasks ---
    def create_task(
        self,
        payload: TaskCreate,
        correlation_id: str | None = None,
        initial_state: TaskState = TaskState.QUEUED,
        approval_required: bool = False,
    ) -> TaskRecord:
        tid = new_id("tsk")
        cid = correlation_id or new_id("cor")
        now = utc_now_iso()
        rec = TaskRecord(
            task_id=tid,
            correlation_id=cid,
            objective=redact_secrets(payload.objective),
            trigger=payload.trigger,
            priority=payload.priority,
            state=initial_state,
            action_type=payload.action_type,
            target=redact_secrets(payload.target),
            cost_estimate_inr=payload.cost_estimate_inr,
            approval_required=approval_required,
            verification_method=payload.verification_method,
            created_at=now,
            updated_at=now,
        )
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO tasks(task_id, correlation_id, objective, trigger, owner, priority, state,
                    action_type, target, cost_estimate_inr, approval_required, verification_method,
                    result_evidence, error, created_at, updated_at)
                VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec.task_id,
                    rec.correlation_id,
                    rec.objective,
                    rec.trigger,
                    rec.owner,
                    rec.priority,
                    rec.state.value,
                    rec.action_type,
                    rec.target,
                    rec.cost_estimate_inr,
                    int(rec.approval_required),
                    rec.verification_method,
                    rec.result_evidence,
                    rec.error,
                    rec.created_at,
                    rec.updated_at,
                ),
            )
        return rec

    def transition_task(
        self,
        task_id: str,
        new_state: TaskState,
        evidence: str | None = None,
        error: str | None = None,
    ) -> TaskRecord:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
            if not row:
                raise KeyError(f"Task {task_id} not found")
            current = TaskState(row["state"])
            if new_state not in ALLOWED_TRANSITIONS[current]:
                raise ValueError(f"Invalid task transition: {current.value} -> {new_state.value}")
            now = utc_now_iso()
            ev = redact_secrets(evidence) if evidence is not None else row["result_evidence"]
            err = redact_secrets(error) if error is not None else row["error"]
            conn.execute(
                "UPDATE tasks SET state=?, result_evidence=?, error=?, updated_at=? WHERE task_id=?",
                (new_state.value, ev, err, now, task_id),
            )
            row = conn.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
        return self._row_to_task(row)

    def list_tasks(self, limit: int = 50) -> list[TaskRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM tasks ORDER BY updated_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [self._row_to_task(r) for r in rows]

    def cancel_active_tasks(self) -> int:
        active = {
            TaskState.QUEUED.value,
            TaskState.PLANNED.value,
            TaskState.WAITING_FOR_APPROVAL.value,
            TaskState.RUNNING.value,
            TaskState.VERIFYING.value,
        }
        placeholders = ",".join("?" for _ in active)
        now = utc_now_iso()
        with self._connect() as conn:
            cur = conn.execute(
                f"UPDATE tasks SET state='CANCELLED', error='Emergency stop triggered', updated_at=? "
                f"WHERE state IN ({placeholders})",
                [now, *active],
            )
            return cur.rowcount

    def _row_to_task(self, r: sqlite3.Row) -> TaskRecord:
        return TaskRecord(
            task_id=r["task_id"],
            correlation_id=r["correlation_id"],
            objective=r["objective"],
            trigger=r["trigger"],
            owner=r["owner"],
            priority=r["priority"],
            state=TaskState(r["state"]),
            action_type=r["action_type"],
            target=r["target"],
            cost_estimate_inr=r["cost_estimate_inr"],
            approval_required=bool(r["approval_required"]),
            verification_method=r["verification_method"],
            result_evidence=r["result_evidence"],
            error=r["error"],
            created_at=r["created_at"],
            updated_at=r["updated_at"],
        )

    # --- Audit Log ---
    def log_audit(
        self,
        correlation_id: str,
        trigger: str,
        objective: str,
        permission_decision: str,
        operation: str,
        target: str,
        result: str,
        evidence: str = "",
    ) -> str:
        aid = new_id("aud")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO audit_log(audit_id, correlation_id, trigger, objective, permission_decision,
                    operation, target, result, evidence, created_at)
                VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    aid,
                    correlation_id,
                    trigger,
                    redact_secrets(objective),
                    permission_decision,
                    operation,
                    redact_secrets(target),
                    result,
                    redact_secrets(evidence),
                    utc_now_iso(),
                ),
            )
        return aid

    def list_audit(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_log ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]

    # --- Content Pipeline ---
    def add_content_item(self, payload: ContentItemCreate) -> ContentItemRecord:
        iid = new_id("vid")
        now = utc_now_iso()
        rec = ContentItemRecord(item_id=iid, updated_at=now, **payload.model_dump())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO content_pipeline(item_id, title, stage, sponsor, due_date, notes, updated_at)
                VALUES(?, ?, ?, ?, ?, ?, ?)
                """,
                (rec.item_id, rec.title, rec.stage, rec.sponsor, rec.due_date, rec.notes, rec.updated_at),
            )
        return rec

    def list_content_items(self) -> list[ContentItemRecord]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM content_pipeline ORDER BY updated_at DESC").fetchall()
        return [ContentItemRecord(**dict(r)) for r in rows]
