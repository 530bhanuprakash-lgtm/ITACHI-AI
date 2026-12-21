"""VOICE — Provider registry (Gemini Live primary slot, local/browser fallbacks)."""

from __future__ import annotations

import os
from typing import Any


def get_voice_providers_status() -> list[dict[str, Any]]:
    gemini_key = bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))
    return [
        {
            "id": "gemini_live",
            "tier": "PRIMARY",
            "name": "Gemini Live Native Audio",
            "status": "key_present_unverified" if gemini_key else "unauthenticated",
            "zero_cost_compatible": True,
            "languages": ["en-IN", "hi-IN", "Hinglish"],
            "note": "Primary target; requires verified API key & quota check before streaming."
            if not gemini_key
            else "Key detected in environment; live session handshake not yet verified.",
        },
        {
            "id": "secondary_realtime",
            "tier": "SECONDARY",
            "name": "Secondary Real-Time Provider",
            "status": "disabled_budget",
            "zero_cost_compatible": False,
            "languages": ["en", "hi"],
            "note": "Disabled under INR 0 spending limit.",
        },
        {
            "id": "local_pipeline",
            "tier": "OFFLINE",
            "name": "Local Multilingual Speech Pipeline",
            "status": "not_installed",
            "zero_cost_compatible": True,
            "languages": ["en", "hi"],
            "note": "Deferred on 4 GB VRAM / low-free-RAM host until headroom allows.",
        },
        {
            "id": "web_speech_fallback",
            "tier": "EMERGENCY",
            "name": "WebView2 / Browser Web Speech + Procedural Audio",
            "status": "available",
            "zero_cost_compatible": True,
            "languages": ["en-IN", "en-US"],
            "note": "Clearly labeled lower-quality fallback available immediately offline/zero-cost.",
        },
    ]
