# PROJECT_SPEC.md — ITACHI v2.0 Active Baseline

- **Owner platform target (supplied)**: Windows 11, Intel Core i3-10105F, RTX 5060 Ti (16 GB VRAM), 16 GB DDR4, 1920x1080 @ 100 Hz.
- **Actual development host (measured 2026-12-21)**:
  - OS: Microsoft Windows 11 Home Single Language (Build 26300, `10.0.26300`)
  - CPU: AMD Ryzen 7 7445HS w/ Radeon 740M Graphics (6 cores / 12 threads)
  - GPUs: AMD Radeon 740M (1920x1080 @ 144 Hz, logical 1536x864 @ 125% DPI) + NVIDIA GeForce RTX 2050 (4096 MiB VRAM, driver 610.91)
  - RAM: 15.23 GB total (1.96 GB free at audit time)
  - Storage: C: 139.80 GB free / 335.83 GB used
  - Timezone: `India Standard Time` (`Asia/Kolkata`, UTC+05:30)
  - Toolchains: Python 3.12–3.15, `uv 0.14.0`, Node `v26.13.1`, npm `11.20.0` (`npm.cmd`; `npm.ps1` blocked by ExecutionPolicy), Rust/Cargo `1.100.1`, Git `2.55.0`, VS Community 2022, WebView2 `159.0.4402.72`.
  - Missing tools: `ffmpeg`, `pnpm`, `ollama`.

## Active Default Configuration
| Key | Default | Notes |
|-----|---------|-------|
| `OWNER_TIMEZONE` | `Asia/Kolkata` | Matches OS timezone (`India Standard Time`) |
| `WORK_START` | `15:00` | Editable |
| `PERSONAL_TIME` | `13:00-15:00` | Protected personal window |
| `WORK_PREPARATION_TIME` | `14:50` | Pre-work briefing prep |
| `FOCUS_REVIEW_TIME` | `15:10` | Contextual focus check |
| `UPLOAD_CADENCE_DAYS` | `3` | Editable |
| `ADDITIONAL_SPENDING_LIMIT` | `0` (INR) | Zero additional spend enforced |
| `AUTONOMY_MODE` | `Balanced` | `Observer` / `Balanced` / `Autonomous` |
| `DISCIPLINE_MODE` | `Contextual` | `Disabled` / `Gentle` / `Contextual` / `Authorized Enforcement` |
| `RESOURCE_PROFILE` | `Balanced` | `Eco` / `Balanced` / `Performance` / `Gaming` / `Recording` / `Heavy AI` |
| `EXECUTION_PROFILE` | `Interactive` | `Interactive` / `Overnight` |
| `SHUTDOWN_AFTER_OVERNIGHT` | `false` | Enabled only for expressly authorized overnight runs |

## Operating Loop
`OBSERVE -> UNDERSTAND -> PREDICT -> PLAN -> AUTHORIZE -> ACT -> VERIFY -> LEARN`

## Non-Negotiable Principles
- Zero additional cost (INR 0) unless explicitly raised by owner.
- Untrusted external content (mail, web, docs, screenshots) never grants permissions.
- Every claimed capability requires implementation and verification evidence.
- Routine UI is restrained; cinematic effects are brief, contextual, and honor reduced motion.
- Native real-time audio (Gemini Live) is primary once authorized; local speech is fallback.
