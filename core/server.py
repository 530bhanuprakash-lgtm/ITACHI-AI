"""FastAPI loopback IPC server for ITACHI (127.0.0.1:47821, token-authenticated)."""

from __future__ import annotations

import json
import os

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import __version__
from .config import DB_PATH, DIST_DIR, ItachiConfig, collect_hardware_snapshot, get_or_create_ipc_token
from .cortex import Cortex
from .discipline import evaluate_routine_window
from .guardian import Guardian
from .memory import MemoryStore
from .models import (
    CommandRequest,
    CommandResponse,
    ContentItemCreate,
    MemoryCreate,
    TaskCreate,
    TaskState,
)
from .nexus import get_connectors_status
from .voice import get_voice_providers_status


def create_app(db_path=DB_PATH, require_auth: bool = True) -> FastAPI:
    app = FastAPI(title="ITACHI Core IPC", version=__version__)
    memory = MemoryStore(db_path)
    saved = memory.load_settings()
    config = ItachiConfig(**saved) if saved else ItachiConfig()
    guardian = Guardian(config)
    cortex = Cortex(config, memory, guardian)
    ipc_token = get_or_create_ipc_token()
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:1420",
            "http://127.0.0.1:1420",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "tauri://localhost",
        ],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Content-Type", "X-ITACHI-Token"],
    )

    def verify_token(x_itachi_token: str | None = Header(default=None)) -> None:
        if not require_auth:
            return
        if x_itachi_token != ipc_token:
            raise HTTPException(status_code=401, detail="Invalid or missing X-ITACHI-Token header.")

    @app.get("/api/health")
    def health() -> dict:
        return {
            "status": "ok",
            "version": __version__,
            "emergency_stopped": guardian.emergency_stopped,
            "auth_required": require_auth,
        }

    @app.get("/api/briefing", dependencies=[Depends(verify_token)])
    def briefing() -> dict:
        return cortex.build_briefing()

    @app.get("/api/hardware", dependencies=[Depends(verify_token)])
    def hardware() -> dict:
        return collect_hardware_snapshot(config.owner_timezone).model_dump()

    @app.get("/api/routine", dependencies=[Depends(verify_token)])
    def routine() -> dict:
        return evaluate_routine_window(config)

    @app.get("/api/config", dependencies=[Depends(verify_token)])
    def get_config() -> dict:
        return config.model_dump()

    @app.put("/api/config", dependencies=[Depends(verify_token)])
    def update_config(updated: ItachiConfig) -> dict:
        nonlocal config
        config = updated
        guardian.config = updated
        cortex.config = updated
        memory.save_settings(updated.model_dump())
        return config.model_dump()

    @app.post("/api/command", response_model=CommandResponse, dependencies=[Depends(verify_token)])
    def command(req: CommandRequest) -> CommandResponse:
        return cortex.handle_command(req)

    @app.post("/api/emergency-stop", dependencies=[Depends(verify_token)])
    def emergency_stop() -> dict:
        guardian.trigger_emergency_stop()
        cancelled = memory.cancel_active_tasks()
        memory.log_audit(
            "emergency_stop", "owner", "Emergency stop triggered", "allow", "emergency_stop", "all_tasks", "CANCELLED", f"cancelled={cancelled}"
        )
        return {"emergency_stopped": True, "cancelled_tasks": cancelled}

    @app.post("/api/emergency-stop/clear", dependencies=[Depends(verify_token)])
    def clear_emergency_stop() -> dict:
        guardian.clear_emergency_stop()
        return {"emergency_stopped": False}

    # --- Memory ---
    @app.get("/api/memories", dependencies=[Depends(verify_token)])
    def list_memories(query: str = "", include_superseded: bool = False) -> list[dict]:
        return [m.model_dump() for m in memory.list_memories(include_superseded=include_superseded, query=query)]

    @app.post("/api/memories", dependencies=[Depends(verify_token)])
    def create_memory(payload: MemoryCreate) -> dict:
        return memory.add_memory(payload).model_dump()

    @app.post("/api/memories/{memory_id}/correct", dependencies=[Depends(verify_token)])
    def correct_memory(memory_id: str, payload: MemoryCreate) -> dict:
        rec = memory.correct_memory(memory_id, payload)
        if not rec:
            raise HTTPException(status_code=404, detail="Memory not found")
        return rec.model_dump()

    @app.delete("/api/memories/{memory_id}", dependencies=[Depends(verify_token)])
    def delete_memory(memory_id: str) -> dict:
        ok = memory.delete_memory(memory_id)
        if not ok:
            raise HTTPException(status_code=404, detail="Memory not found")
        return {"deleted": True, "memory_id": memory_id}

    @app.get("/api/memories/export", dependencies=[Depends(verify_token)])
    def export_memories() -> list[dict]:
        return memory.export_all_memories()

    # --- Tasks ---
    @app.get("/api/tasks", dependencies=[Depends(verify_token)])
    def list_tasks(limit: int = 50) -> list[dict]:
        return [t.model_dump() for t in memory.list_tasks(limit=limit)]

    @app.post("/api/tasks", dependencies=[Depends(verify_token)])
    def create_task(payload: TaskCreate) -> dict:
        decision = guardian.evaluate(
            payload.action_type,
            raw_text=payload.objective,
            cost_estimate_inr=payload.cost_estimate_inr,
            untrusted_source=payload.untrusted_source,
        )
        if decision.decision == "deny":
            raise HTTPException(status_code=403, detail=decision.reason)
        init_state = (
            TaskState.WAITING_FOR_APPROVAL if decision.decision == "require_approval" else TaskState.QUEUED
        )
        return memory.create_task(
            payload, initial_state=init_state, approval_required=(decision.decision == "require_approval")
        ).model_dump()

    @app.post("/api/tasks/{task_id}/cancel", dependencies=[Depends(verify_token)])
    def cancel_task(task_id: str) -> dict:
        try:
            return memory.transition_task(task_id, TaskState.CANCELLED, error="Cancelled by owner").model_dump()
        except KeyError:
            raise HTTPException(status_code=404, detail="Task not found")
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc))

    # --- Audit, Connectors, Voice, Content ---
    @app.get("/api/audit", dependencies=[Depends(verify_token)])
    def audit(limit: int = 50) -> list[dict]:
        return memory.list_audit(limit=limit)

    @app.get("/api/connectors", dependencies=[Depends(verify_token)])
    def connectors() -> list[dict]:
        return get_connectors_status()

    @app.get("/api/voice", dependencies=[Depends(verify_token)])
    def voice() -> list[dict]:
        return get_voice_providers_status()

    @app.get("/api/content", dependencies=[Depends(verify_token)])
    def list_content() -> list[dict]:
        return [c.model_dump() for c in memory.list_content_items()]

    @app.post("/api/content", dependencies=[Depends(verify_token)])
    def create_content(payload: ContentItemCreate) -> dict:
        return memory.add_content_item(payload).model_dump()

    # --- Serve bundled desktop UI (standalone portable exe mode) ---
    assets_dir = DIST_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/", response_class=HTMLResponse)
    def serve_index() -> HTMLResponse:
        index_file = DIST_DIR / "index.html"
        if not index_file.is_file():
            return HTMLResponse(
                "<h1>ITACHI Core is running</h1><p>Desktop UI bundle not found. Run <code>npm.cmd run build</code> inside <code>desktop/</code>.</p>",
                status_code=200,
            )
        html = index_file.read_text(encoding="utf-8")
        # Inject local loopback session token directly into the served page so
        # double-clicking ITACHI.exe works immediately on any Windows laptop.
        bootstrap = f'<script>window.__ITACHI_TOKEN__ = {json.dumps(ipc_token).replace("<", chr(92) + "u003c")};</script>'
        if not os.environ.get("ITACHI_DESKTOP"):
            html = html.replace("</head>", f"{bootstrap}</head>", 1)
        return HTMLResponse(html, status_code=200, headers={"Cache-Control": "no-store", "X-Frame-Options": "DENY"})

    @app.get("/{full_path:path}")
    def serve_static_fallback(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API endpoint not found")
        candidate = (DIST_DIR / full_path).resolve()
        if candidate.is_relative_to(DIST_DIR.resolve()) and candidate.is_file():
            return FileResponse(str(candidate))
        index_file = DIST_DIR / "index.html"
        if index_file.is_file():
            return serve_index()
        raise HTTPException(status_code=404, detail="Not found")

    return app


if not os.environ.get("ITACHI_DESKTOP"):
    app = create_app()
