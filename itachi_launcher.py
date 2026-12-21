"""Standalone portable Windows launcher for ITACHI.exe.

Runs the local FastAPI core + bundled React desktop UI on 127.0.0.1,
automatically sets up %LOCALAPPDATA%\\ITACHI, injects the session IPC token
over same-origin loopback, and opens a standalone app window.
"""

from __future__ import annotations

import argparse
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser

import uvicorn

from core.config import DATA_DIR, DB_PATH, ROOT_DIR
from core.server import create_app


def _find_free_port(preferred: int = 47821) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("127.0.0.1", preferred))
            return preferred
        except OSError:
            s.bind(("127.0.0.1", 0))
            return int(s.getsockname()[1])


def _wait_for_health(url: str, timeout_s: float = 15.0) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{url}/api/health", timeout=1.0) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.15)
    return False


def _open_app_window(url: str) -> None:
    edge_candidates = [
        shutil.which("msedge"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for edge in edge_candidates:
        if edge and os.path.isfile(edge):
            try:
                subprocess.Popen(
                    [edge, f"--app={url}", "--window-size=1040,720"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return
            except Exception:
                pass
    webbrowser.open(url)


def main() -> int:
    parser = argparse.ArgumentParser(description="ITACHI Autonomous Personal Intelligence")
    parser.add_argument("--port", type=int, default=0, help="Port to bind on 127.0.0.1")
    parser.add_argument("--no-browser", action="store_true", help="Do not open app window")
    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    port = args.port if args.port > 0 else _find_free_port(47821)
    url = f"http://127.0.0.1:{port}"

    print("=" * 60)
    print("  ITACHI v2.0 — Autonomous Personal Intelligence System")
    print("=" * 60)
    print(f"  Data dir : {ROOT_DIR}")
    print(f"  Database : {DB_PATH}")
    print(f"  Local UI : {url}")
    print("  Privacy  : Bound to 127.0.0.1 only (loopback).")
    print("  Stop     : Press Ctrl+C or close this window.")
    print("=" * 60)

    app = create_app(db_path=DB_PATH, require_auth=True)

    if not args.no_browser:
        def opener() -> None:
            if _wait_for_health(url):
                _open_app_window(url)

        threading.Thread(target=opener, daemon=True).start()

    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    server.run()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(0)
    except Exception as exc:
        print(f"\n[ITACHI ERROR] {exc}", file=sys.stderr)
        if getattr(sys, "frozen", False):
            input("Press Enter to exit...")
        raise SystemExit(1)
