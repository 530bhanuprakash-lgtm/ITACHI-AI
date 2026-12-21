# DECISIONS.md — Architecture & Product Decision Log

| Date | Decision | Rationale | Reversible |
|------|----------|-----------|------------|
| 2026-12-21 | Use Python 3.12 (via `uv`) for `core/` | Better wheel compatibility for Windows AI/audio packages than Python 3.15 | Yes |
| 2026-12-21 | FastAPI + SQLite (WAL) on `127.0.0.1:47821` with session token | Zero cost, lightweight, durable ACID state, safe loopback IPC | Yes |
| 2026-12-21 | Tauri 2 + React/TS/Vite for `desktop/` | Low idle RAM target, native Windows transparency/WebView2 already installed | Yes |
| 2026-12-21 | Do NOT copy code from `KenKaiii/Roamies` | Verified license is `AGPL-3.0`; study architectural ideas only | N/A |
| 2026-12-21 | Zero-cost default; hardware-aware resource profiles | Actual host has 4 GB VRAM & ~2 GB free RAM; no API keys set | Yes |
| 2026-12-21 | Procedural Web Audio for sound cues | Original, zero licensing risk, tiny footprint | Yes |
| 2026-12-21 | Include Original Optical Core alternative alongside Sharingan/Mangekyo | Supports clean public distribution and asset provenance | Yes |
