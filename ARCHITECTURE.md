# ARCHITECTURE.md — ITACHI Modular Architecture

## Logical Modules (Single Lightweight Core + Desktop Shell)

```
desktop/ (React + TypeScript + Vite + Tauri 2 transparent shell)
   |  authenticated loopback IPC (X-ITACHI-Token header, 127.0.0.1:47821)
   v
core/ (Python 3.12 + FastAPI + SQLite WAL)
   ├── config.py        Central validated configuration & hardware telemetry
   ├── models.py        Typed Pydantic contracts & task state machine
   ├── memory.py        MEMORY: durable SQLite store (records, corrections, tasks, events, audit, creator pipeline)
   ├── guardian.py      GUARDIAN: permission decisions, approval gates, prompt-injection guard, secret redaction, emergency stop
   ├── cortex.py        CORTEX: FAST/DEEP path routing, deterministic commands, briefing generator
   ├── voice.py         VOICE: provider registry (Gemini Live slot, secondary, offline, emergency) + status
   ├── discipline.py    DISCIPLINE: routine windows, quiet/recording mode, focus evaluation
   ├── nexus.py         NEXUS: connector status registry (Gmail, Calendar, Drive, Sheets, YouTube, vidIQ, GitHub)
   └── server.py        FastAPI app exposing typed local IPC endpoints
```

## Task State Machine
`QUEUED -> PLANNED -> WAITING_FOR_APPROVAL -> RUNNING -> VERIFYING -> SUCCEEDED`
Terminal/exception states: `BLOCKED`, `FAILED`, `CANCELLED`.
Every action writes an audit record with `correlation_id`, `trigger`, `permission_decision`, `target`, `result`, and `evidence`.

## Security & IPC Boundary
- Backend binds exclusively to `127.0.0.1:47821`.
- Generates a random session bearer token stored in `.itachi_token` (gitignored, local user only).
- Consequential operations require explicit approval tokens; prompt-injection patterns in untrusted inputs are flagged and denied.
