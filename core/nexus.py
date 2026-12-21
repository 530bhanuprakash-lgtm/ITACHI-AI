"""NEXUS — Honest connector status registry (no fake connected badges)."""

from __future__ import annotations

import os
import shutil
from typing import Any


def get_connectors_status() -> list[dict[str, Any]]:
    has_github = bool(os.environ.get("GITHUB_TOKEN"))
    has_gemini = bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))
    return [
        {
            "id": "gmail",
            "name": "Gmail",
            "status": "unauthenticated",
            "read": False,
            "write": False,
            "scope_note": "OAuth 2.0 required for sponsor thread extraction & drafts.",
        },
        {
            "id": "google_calendar",
            "name": "Google Calendar",
            "status": "unauthenticated",
            "read": False,
            "write": False,
            "scope_note": "OAuth 2.0 required for schedule conflict detection.",
        },
        {
            "id": "google_drive",
            "name": "Google Drive",
            "status": "unauthenticated",
            "read": False,
            "write": False,
            "scope_note": "OAuth 2.0 required for scripts/recordings/assets.",
        },
        {
            "id": "google_sheets",
            "name": "Google Sheets",
            "status": "unauthenticated",
            "read": False,
            "write": False,
            "scope_note": "OAuth 2.0 required for content & sponsor sheets.",
        },
        {
            "id": "youtube",
            "name": "YouTube / Studio",
            "status": "unauthenticated",
            "read": False,
            "write": False,
            "scope_note": "OAuth 2.0 required for analytics & upload preparation.",
        },
        {
            "id": "vidiq",
            "name": "vidIQ",
            "status": "unauthenticated",
            "read": False,
            "write": False,
            "scope_note": "Subscription does not imply unrestricted API access.",
        },
        {
            "id": "github",
            "name": "GitHub",
            "status": "token_present_unverified" if has_github else "local_git_only",
            "read": has_github,
            "write": False,
            "scope_note": "git CLI available locally." if shutil.which("git") else "git CLI not found.",
        },
        {
            "id": "gemini",
            "name": "Gemini API / Live",
            "status": "key_present_unverified" if has_gemini else "unauthenticated",
            "read": False,
            "write": False,
            "scope_note": "Set GEMINI_API_KEY and verify free-tier quota before live routing.",
        },
    ]
