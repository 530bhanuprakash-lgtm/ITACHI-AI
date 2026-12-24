# Freefall ↔ ITACHI Spatial Integration

The full **Freefall** repository (`https://github.com/walidboulanouar/freefall`, MIT License) is vendored cleanly under [`vendor/freefall`](../../vendor/freefall) with its own isolated Python 3.12 virtual environment (`vendor/freefall/.venv`).

**Neither ITACHI's existing code (`native/`, `core/`, `desktop/`) nor Freefall's upstream source (`vendor/freefall/`) has been modified.** They work together through the non-invasive bridge in this folder.

## Layout
- `vendor/freefall/` — Complete upstream Freefall repo (`src/freefall`, `clients/windows`, `protocol/`, `assets/`, `scripts/`, `docs/`, `LICENSE`, `pyproject.toml`, etc.)
- `vendor/freefall/.venv/` — Dedicated Python 3.12 venv with `freefall==0.3.1` editable and all 36 pinned dependencies installed.
- `bridges/freefall/bridge.py` — Pure stdlib bridge connecting `ws://127.0.0.1:8765/v1/session` to `\\.\pipe\ItachiSpatial-control`.
- `bridges/freefall/start_all.ps1` & `Start_ITACHI_Freefall.bat` — One-click launcher starting ITACHI + vendored Freefall `serve` + bridge together.
- `bridges/freefall/start_combined.ps1` — Bridge-only launcher if you already started Freefall yourself.

## Quick Start (One Click)
Double-click [`Start_ITACHI_Freefall.bat`](../../Start_ITACHI_Freefall.bat), or run:
```powershell
powershell -ExecutionPolicy Bypass -File bridges\freefall\start_all.ps1
```

### Common Options
- Use a real AI provider (set your env key first, e.g. `OPENAI_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`):
  ```powershell
  powershell -ExecutionPolicy Bypass -File bridges\freefall\start_all.ps1 -Provider gemini:gemini-2.5-flash -Mode dry-run
  ```
- Switch ITACHI eye style on connect:
  ```powershell
  powershell -ExecutionPolicy Bypass -File bridges\freefall\start_all.ps1 -Eye sharingan
  ```
- Send a first request automatically:
  ```powershell
  powershell -ExecutionPolicy Bypass -File bridges\freefall\start_all.ps1 -Send "hi"
  ```

## Every Freefall CLI Command Works Directly
```powershell
vendor\freefall\.venv\Scripts\freefall.exe --help
vendor\freefall\.venv\Scripts\freefall.exe doctor
vendor\freefall\.venv\Scripts\freefall.exe run --provider fake:demo --decider local --text hi
vendor\freefall\.venv\Scripts\freefall.exe serve --host 127.0.0.1 --port 8765 --provider fake:demo --decider local
vendor\freefall\.venv\Scripts\freefall.exe mcp
```

## Safety Defaults
- Default mode is **`dry-run`** (plans and shows ITACHI's `Dart` pointer & Oculus eye gaze without posting OS clicks).
- Any `confirm.request` from Freefall is **automatically declined** by the headless bridge (matching Freefall protocol v1 security rules).
- Loopback-only WebSocket (`ws://127.0.0.1:8765`) and current-user-only Windows named pipe (`\\.\pipe\ItachiSpatial-control`).
