# KNOWN_ISSUES.md — Known Limitations & Blockers

1. **Hardware delta vs target spec**: Dev host is AMD Ryzen 7 7445HS + RTX 2050 (4 GB VRAM) with only ~1.96 GB free RAM at audit time. Heavy local LLMs and multi-model voice pipelines are deferred on this host.
2. **PowerShell execution policy**: `npm.ps1` is blocked by execution policy; use `npm.cmd`.
3. **Missing optional tools**: `ffmpeg`, `pnpm`, and `ollama` are not installed.
4. **No external API keys / OAuth configured**: Gemini Live, Gmail, Calendar, Drive, Sheets, YouTube, vidIQ, and GitHub connectors honestly report `unauthenticated`.
5. **Tauri 2 Rust build**: Full `cargo build` for Tauri 2 may require substantial RAM; frontend Vite build and Tauri config are verified separately until headroom allows native compilation.
