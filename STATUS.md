# STATUS.md — Current State & Next Actions

**Last updated**: 2026-12-21
**Phase**: Vertical Slice Milestone 1 complete (Phase 0 verified, Phase 1 verified, Phase 2 frontend built).

## Completed & Verified
- Phase 0 audit: actual Windows 11 hardware, toolchains, env vars, and reference repo licenses (`opensky` MIT, `Roamies` AGPL-3.0).
- Phase 1 `core/` backend: FastAPI loopback IPC (`127.0.0.1:47821`, token auth), SQLite WAL `MEMORY` store (CRUD, correction/superseding, export, delete, secret redaction), task state machine, `GUARDIAN` (INR 0 cap, approval gate, prompt-injection blocker, emergency stop), `DISCIPLINE` routine window evaluator, `CORTEX` fast-path router, honest `NEXUS` & `VOICE` registries. Verified: **7/7 pytest passed**.
- Phase 2 `desktop/` UI: React/TS/Vite + Tauri 2 config, procedural Optical Core (3-tomoe Sharingan, Itachi 3-bladed Mangekyo preview, Original geometric aperture), Ambient/Mission/Control Center modes, procedural Web Audio cues, Windows launchers (`launch_itachi.ps1`, `start_itachi.bat`). Verified: **`tsc -b && vite build` passed in 1.09s**.

## Next Prioritized Actions
1. Run `start_itachi.bat` and visually inspect the live UI + connect using `.itachi_token`.
2. Build Tauri 2 native transparent overlay (`cargo build`) once RAM headroom allows; verify alpha click-through over Chrome/Explorer/editor.
3. Configure `GEMINI_API_KEY` (after verifying free-tier quota) and implement the Gemini Live native-audio adapter + voice auditions.
4. Implement Phase 4 Windows computer use (`VISION` / `CONTROL` / visible cursor).
5. Implement Phase 5 OAuth connectors (Gmail, Calendar, Drive, Sheets, YouTube, GitHub).
