"""Central validated configuration and real-time hardware telemetry."""

from __future__ import annotations

import os
import platform
import secrets
from datetime import datetime
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

import psutil
from pydantic import BaseModel, Field

import sys

if getattr(sys, "frozen", False):
    # Running inside a PyInstaller standalone executable.
    BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    _local_app_data = os.environ.get("LOCALAPPDATA")
    ROOT_DIR = (Path(_local_app_data) / "ITACHI") if _local_app_data else (Path.home() / ".itachi")
else:
    ROOT_DIR = Path(__file__).resolve().parent.parent
    BUNDLE_DIR = ROOT_DIR

DATA_DIR = ROOT_DIR / "data"
DB_PATH = DATA_DIR / "itachi.db"
TOKEN_PATH = ROOT_DIR / ".itachi_token"
DIST_DIR = BUNDLE_DIR / "desktop" / "dist"

# Explicit override is useful for isolated diagnostics; never bundled user data.
if os.environ.get("ITACHI_DATA_HOME"):
    ROOT_DIR = Path(os.environ["ITACHI_DATA_HOME"]).resolve()
    DATA_DIR = ROOT_DIR / "data"
    DB_PATH = DATA_DIR / "itachi.db"
    TOKEN_PATH = ROOT_DIR / ".itachi_token"

_session_token = secrets.token_urlsafe(32)


class ItachiConfig(BaseModel):
    owner_timezone: str = Field(default="Asia/Kolkata")
    work_start: str = Field(default="15:00")
    personal_time: str = Field(default="13:00-15:00")
    work_preparation_time: str = Field(default="14:50")
    focus_review_time: str = Field(default="15:10")
    upload_cadence_days: int = Field(default=3, ge=1, le=60)
    additional_spending_limit_inr: float = Field(default=0.0, ge=0.0)
    autonomy_mode: Literal["Observer", "Balanced", "Autonomous"] = "Balanced"
    discipline_mode: Literal[
        "Disabled", "Gentle", "Contextual", "Authorized Enforcement"
    ] = "Contextual"
    resource_profile: Literal[
        "Eco", "Balanced", "Performance", "Gaming", "Recording", "Heavy AI"
    ] = "Balanced"
    execution_profile: Literal["Interactive", "Overnight"] = "Interactive"
    shutdown_after_overnight: bool = False
    quiet_mode: bool = False
    recording_mode: bool = False
    reduced_motion: bool = False
    optical_theme: Literal["standard", "original"] = "standard"
    voice_volume: float = Field(default=0.7, ge=0.0, le=1.0)
    sfx_volume: float = Field(default=0.5, ge=0.0, le=1.0)
    ipc_host: str = "127.0.0.1"
    ipc_port: int = 47821


class HardwareSnapshot(BaseModel):
    os_name: str
    os_release: str
    python_version: str
    cpu_count_logical: int
    cpu_percent: float
    ram_total_gb: float
    ram_used_gb: float
    ram_free_gb: float
    ram_percent: float
    disk_total_gb: float
    disk_free_gb: float
    local_time_iso: str
    timezone: str


def get_or_create_ipc_token() -> str:
    """Return a persistent random loopback IPC token (never logged or committed)."""
    if getattr(sys, "frozen", False):
        return _session_token
    env_token = os.environ.get("ITACHI_IPC_TOKEN")
    if env_token:
        return env_token.strip()
    if TOKEN_PATH.exists():
        token = TOKEN_PATH.read_text(encoding="utf-8").strip()
        if len(token) >= 32:
            return token
    token = secrets.token_urlsafe(32)
    TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_PATH.write_text(token, encoding="utf-8")
    return token


def collect_hardware_snapshot(tz_name: str = "Asia/Kolkata") -> HardwareSnapshot:
    """Measure actual host hardware and local time without fabricating values."""
    vm = psutil.virtual_memory()
    disk_target = str(ROOT_DIR.anchor or "/")
    du = psutil.disk_usage(disk_target)
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = ZoneInfo("UTC")
        tz_name = "UTC"
    now = datetime.now(tz)
    return HardwareSnapshot(
        os_name=platform.system(),
        os_release=f"{platform.release()} ({platform.version()})",
        python_version=platform.python_version(),
        cpu_count_logical=psutil.cpu_count(logical=True) or 0,
        cpu_percent=psutil.cpu_percent(interval=None),
        ram_total_gb=round(vm.total / (1024**3), 2),
        ram_used_gb=round(vm.used / (1024**3), 2),
        ram_free_gb=round(vm.available / (1024**3), 2),
        ram_percent=vm.percent,
        disk_total_gb=round(du.total / (1024**3), 2),
        disk_free_gb=round(du.free / (1024**3), 2),
        local_time_iso=now.isoformat(timespec="seconds"),
        timezone=tz_name,
    )
