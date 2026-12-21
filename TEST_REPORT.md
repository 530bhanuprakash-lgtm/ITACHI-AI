# TEST_REPORT.md — Verification Evidence

**Date**: 2026-12-21
**Environment**: Windows 11 Home Single Language (Build 26300), AMD Ryzen 7 7445HS, RTX 2050 (4 GB VRAM), 15.23 GB RAM, Python 3.12.10, Node v26.13.1, npm 11.20.0.

## Executed Tests
| Suite | Command | Result | Evidence |
|-------|---------|--------|----------|
| Core Backend Unit + API Tests | `.venv\Scripts\python.exe -m pytest -v` | **7 passed in 0.45s** | `test_hardware_snapshot_real_values`, `test_memory_crud_correction_and_secret_redaction`, `test_task_state_machine_enforced`, `test_guardian_blocks_injection_spending_and_consequential`, `test_secret_redaction_patterns`, `test_discipline_routine_windows`, `test_api_auth_and_end_to_end_commands` |
| Desktop TypeScript + Vite Build | `cd desktop && npm.cmd run build` | **PASSED in 1.09s** | `dist/index.html` (0.43 kB), `dist/assets/index-BvE-qMYZ.css` (4.27 kB), `dist/assets/index-Br-QBB9g.js` (159.55 kB) |

## Bugs Found & Fixed During Verification
1. `ZoneInfo("Asia/Kolkata")` failed on Windows without `tzdata` → installed `tzdata==2026.6` into `.venv`.
2. `WORK_PREPARATION` (14:50–15:00) overlapped `PERSONAL_TIME` (13:00–15:00) → ordered `WORK_PREPARATION` check before `PERSONAL_TIME` in `core/discipline.py`.

## Not Yet Verified (Honest Disclosure)
- Native Tauri 2 Rust binary compilation (`cargo build`) not yet executed (deferred to avoid exhausting ~1.96 GB free RAM).
- True Windows desktop alpha transparency over Chrome/Explorer/editor not yet visually verified.
- Gemini Live native audio, local speech pipeline, and OAuth connectors remain unauthenticated / not installed.
- Computer use (VISION/CONTROL visible cursor), cloud node, and mobile PWA not yet implemented.
