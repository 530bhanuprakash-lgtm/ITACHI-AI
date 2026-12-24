"""
First-run screen, keyboard, and mouse consent gate for ITACHI + Freefall.

Modeled after Freefall's `clients/core/src/consent.rs`:
- Asks once before the first screen frame or input action is sent.
- Records accepted recipients and capabilities in
  `%LOCALAPPDATA%\\ITACHI\\Spatial\\freefall-consent.json`.
- Re-asks automatically whenever a new AI provider or elevated capability
  (keyboard/mouse control) is requested.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Callable


def default_consent_path() -> Path:
    local = os.environ.get("LOCALAPPDATA")
    if local:
        return Path(local) / "ITACHI" / "Spatial" / "freefall-consent.json"
    return Path.home() / ".itachi" / "freefall-consent.json"


def load_consent(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {
            "accepted_providers": sorted(set(data.get("accepted_providers") or [])),
            "keyboard_mouse": bool(data.get("keyboard_mouse", False)),
            "screen_capture": bool(data.get("screen_capture", False)),
        }
    except (OSError, json.JSONDecodeError, AttributeError):
        return {"accepted_providers": [], "keyboard_mouse": False, "screen_capture": False}


def save_consent(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "accepted_providers": sorted(set(state.get("accepted_providers") or [])),
        "keyboard_mouse": bool(state.get("keyboard_mouse", False)),
        "screen_capture": bool(state.get("screen_capture", False)),
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def check_consent(
    provider: str,
    mode: str,
    path: Path | None = None,
    yes: bool = False,
    ask: Callable[[str], str | None] | None = None,
) -> tuple[bool, str]:
    """
    Ensure the user has granted screen capture and (for `drive`) keyboard/mouse access.

    Returns (allowed, reason).
    """
    consent_path = path or default_consent_path()
    state = load_consent(consent_path)
    needs_drive = mode == "drive"
    needs_screen = not state["screen_capture"]
    needs_provider = provider not in state["accepted_providers"]
    needs_input = needs_drive and not state["keyboard_mouse"]

    if not (needs_screen or needs_provider or needs_input):
        return True, "previously accepted"

    def _prompt(q: str) -> str | None:
        if ask is not None:
            return ask(q)
        if not sys.stdin.isatty():
            return None
        try:
            return input(q)
        except (EOFError, KeyboardInterrupt):
            return None

    if yes:
        if needs_screen:
            state["screen_capture"] = True
        if needs_provider:
            state["accepted_providers"].append(provider)
        if needs_input:
            state["keyboard_mouse"] = True
        save_consent(consent_path, state)
        return True, "accepted via --yes"

    parts = []
    if needs_screen or needs_provider:
        parts.append(f"capture your screen and send it to '{provider}'")
    if needs_input:
        parts.append("control your keyboard and mouse (Ctrl+Alt+End or Esc twice stops immediately)")

    msg = (
        "\n[ITACHI Permissions]\n"
        f"ITACHI + Freefall requests permission to: {' AND '.join(parts)}.\n"
        "Nothing is captured or clicked until you accept.\n"
        "Allow? [y/N]: "
    )
    ans = _prompt(msg)
    if ans is None or ans.strip().lower() not in ("y", "yes"):
        return False, "permission declined (or no interactive terminal; pass --yes to accept)"

    if needs_screen:
        state["screen_capture"] = True
    if needs_provider:
        state["accepted_providers"].append(provider)
    if needs_input:
        state["keyboard_mouse"] = True
    save_consent(consent_path, state)
    return True, "accepted"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check/record ITACHI + Freefall first-run permissions.")
    parser.add_argument("--provider", default="fake:demo")
    parser.add_argument("--mode", default="dry-run")
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--reset", action="store_true", help="Clear saved permissions and exit")
    args = parser.parse_args(argv)

    path = default_consent_path()
    if args.reset:
        if path.exists():
            path.unlink()
        print(f"[consent] Cleared {path}")
        return 0

    ok, reason = check_consent(args.provider, args.mode, path=path, yes=args.yes)
    print(f"[consent] {'OK' if ok else 'DENIED'}: {reason}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
