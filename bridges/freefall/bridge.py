"""
Non-invasive Freefall <-> ITACHI Spatial bridge (full Windows live client).

Connects an unmodified Freefall brain (`ws://127.0.0.1:8765/v1/session`,
protocol v1) to an unmodified ITACHI Spatial overlay
(`\\\\.\\pipe\\ItachiSpatial-control`, current-user named pipe).

Capabilities:
- Live change-gated Windows screen streaming (mss + Pillow, protocol v1 binary
  frames + media.frame.meta) so Freefall actually sees your screen.
- ITACHI's own custom Dart pointer, glow ring, "ITACHI" label, and Oculus eye
  gaze rendered on every Freefall target/action.
- Optional real Windows mouse/keyboard/hotkey/type execution in `--mode drive`
  using Freefall's own unmodified `freefall.act.windows.WindowsBackend`.
- Interactive mid-task steering: type a new command at any time while Freefall
  is working.

Neither ITACHI's existing code nor Freefall's upstream source is modified.
"""

from __future__ import annotations

import argparse
import base64
import ctypes
import hashlib
import io
import json
import os
import re
import socket
import struct
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Callable
from urllib.parse import urlparse

DEFAULT_WS_URL = "ws://127.0.0.1:8765/v1/session"
DEFAULT_PIPE_NAME = os.environ.get("ITACHI_SPATIAL", "ItachiSpatial") + "-control"
DEFAULT_MODE = "dry-run"
ALLOWED_MODES = ("dry-run", "background", "drive", "guide")

WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
MEDIA_KIND_SCREEN = 1

_DRAW_VERBS = frozenset(
    {
        "point",
        "highlight",
        "box",
        "circle",
        "ellipse",
        "line",
        "arrow",
        "stroke",
        "step",
        "label",
        "card",
        "text",
        "pen",
        "marker",
        "erase",
        "clear",
        "answer",
    }
)

_CLICK_VERBS = frozenset(
    {"click", "double", "double_click", "right", "right_click", "middle", "move", "mouse_move", "hover"}
)

_SCROLL_VERBS = frozenset({"scroll"})

_NUM_RE = r"-?\d+(?:\.\d+)?"


@dataclass(frozen=True)
class DisplayMetrics:
    width: int = 1920
    height: int = 1080
    scale: float = 1.0


def detect_primary_display() -> DisplayMetrics:
    """Return physical primary display dimensions on Windows (safe fallback otherwise)."""
    if sys.platform == "win32":
        try:
            user32 = ctypes.windll.user32
            w = int(user32.GetSystemMetrics(0))
            h = int(user32.GetSystemMetrics(1))
            if w > 0 and h > 0:
                return DisplayMetrics(width=w, height=h, scale=1.0)
        except OSError:
            pass
    return DisplayMetrics()


def get_cursor_pos() -> tuple[float, float]:
    """Return current Windows cursor coordinates (0, 0 on non-Windows)."""
    if sys.platform == "win32":
        try:

            class _POINT(ctypes.Structure):
                _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

            pt = _POINT()
            if ctypes.windll.user32.GetCursorPos(ctypes.byref(pt)):
                return float(pt.x), float(pt.y)
        except OSError:
            pass
    return 0.0, 0.0


@dataclass(frozen=True)
class PointerAction:
    """Normalized visual action extracted from a Freefall WireCommand."""

    kind: str  # "point" | "scroll" | "clear" | "noop"
    x: float = 0.0
    y: float = 0.0
    wheel: int = 0
    is_draw: bool = False
    raw_line: str = ""


def parse_command_line(line: str, target: dict | None = None) -> PointerAction:
    """
    Parse one Freefall `computer.commands` line into an ITACHI pointer action.

    Uses `target` ({x, y}) when present (Freefall's authoritative frame coords),
    otherwise falls back to parsing coordinates directly from the command text.
    """
    stripped = (line or "").strip()
    if not stripped:
        return PointerAction(kind="noop", raw_line=stripped)

    tokens = stripped.split()
    verb = tokens[0].lower()

    if verb == "clear":
        return PointerAction(kind="clear", is_draw=True, raw_line=stripped)

    tx = float(target["x"]) if isinstance(target, dict) and "x" in target else None
    ty = float(target["y"]) if isinstance(target, dict) and "y" in target else None

    if verb in _SCROLL_VERBS:
        nums = [float(n) for n in re.findall(_NUM_RE, stripped)]
        if tx is not None and ty is not None:
            dy = nums[-1] if nums else 0.0
            return PointerAction(
                kind="scroll",
                x=tx,
                y=ty,
                wheel=1 if dy > 0 else (-1 if dy < 0 else 0),
                raw_line=stripped,
            )
        if len(nums) >= 4:
            return PointerAction(
                kind="scroll",
                x=nums[0],
                y=nums[1],
                wheel=1 if nums[3] > 0 else (-1 if nums[3] < 0 else 0),
                raw_line=stripped,
            )
        if len(nums) >= 2:
            dy = nums[1]
            return PointerAction(
                kind="scroll",
                x=0.0,
                y=0.0,
                wheel=1 if dy > 0 else (-1 if dy < 0 else 0),
                raw_line=stripped,
            )
        return PointerAction(kind="noop", raw_line=stripped)

    is_draw = verb in _DRAW_VERBS
    if tx is not None and ty is not None:
        return PointerAction(kind="point", x=tx, y=ty, wheel=0, is_draw=is_draw, raw_line=stripped)

    if verb in _CLICK_VERBS or verb in _DRAW_VERBS:
        after = tokens[1:]
        if verb == "step" and after and after[0].isdigit():
            after = after[1:]
        nums: list[float] = []
        for tok in after:
            if tok.startswith(("@", "#", '"')):
                continue
            if re.fullmatch(_NUM_RE, tok):
                nums.append(float(tok))
                if len(nums) == 2:
                    break
        if len(nums) == 2:
            return PointerAction(kind="point", x=nums[0], y=nums[1], wheel=0, is_draw=is_draw, raw_line=stripped)

    return PointerAction(kind="noop", is_draw=is_draw, raw_line=stripped)


def scale_point(
    x: float,
    y: float,
    frame_size: tuple[int, int] | None,
    display: DisplayMetrics,
) -> tuple[float, float]:
    """Map Freefall frame coordinates into ITACHI Spatial screen coordinates."""
    if frame_size and frame_size[0] > 0 and frame_size[1] > 0:
        sx = (x / frame_size[0]) * display.width
        sy = (y / frame_size[1]) * display.height
    else:
        sx, sy = x, y
    sx = max(0.0, min(float(display.width), sx))
    sy = max(0.0, min(float(display.height), sy))
    return sx, sy


def compute_gaze(x: float, y: float, display: DisplayMetrics) -> tuple[float, float]:
    """Convert screen coordinates to ITACHI Oculus eye gaze vector in [-1, 1]."""
    gx = ((x / max(display.width, 1)) * 2.0) - 1.0
    gy = ((y / max(display.height, 1)) * 2.0) - 1.0
    return max(-1.0, min(1.0, gx)), max(-1.0, min(1.0, gy))


def format_point_command(x: float, y: float, wheel: int = 0) -> str:
    return f"point {x:.1f} {y:.1f} {int(wheel)}"


def format_gaze_command(gx: float, gy: float) -> str:
    return f"gaze {gx:.3f} {gy:.3f}"


def encode_media_frame(kind: int, ts: float, seq: int, payload: bytes) -> bytes:
    """Pack a Freefall protocol v1 binary media frame (13-byte >BdI header)."""
    return struct.pack(">BdI", kind & 0xFF, float(ts), int(seq) & 0xFFFFFFFF) + payload


class SpatialPipeClient:
    """Lightweight client for ITACHI Spatial's existing `ItachiSpatial-control` named pipe."""

    def __init__(self, pipe_name: str = DEFAULT_PIPE_NAME, enabled: bool = True) -> None:
        self.pipe_name = pipe_name
        self.pipe_path = rf"\\.\pipe\{pipe_name}"
        self.enabled = enabled
        self._last_error: str | None = None

    def send(self, command: str) -> str | None:
        if not self.enabled:
            return None
        try:
            with open(self.pipe_path, "r+b", buffering=0) as pipe:
                pipe.write((command.strip() + "\n").encode("utf-8"))
                reply = pipe.readline().decode("utf-8", errors="replace").strip()
                self._last_error = None
                return reply
        except OSError as exc:
            msg = str(exc)
            if msg != self._last_error:
                print(f"[itachi-pipe] {self.pipe_name} unavailable: {msg}", file=sys.stderr)
                self._last_error = msg
            return None

    def point(self, x: float, y: float, wheel: int = 0) -> str | None:
        return self.send(format_point_command(x, y, wheel))

    def gaze(self, gx: float, gy: float) -> str | None:
        return self.send(format_gaze_command(gx, gy))


class MinimalWebSocketClient:
    """Thread-safe RFC 6455 loopback WebSocket client using Python stdlib only."""

    def __init__(self, url: str, timeout: float = 5.0) -> None:
        self.url = url
        self.timeout = timeout
        self._sock: socket.socket | None = None
        self._buf = bytearray()
        self._send_lock = threading.Lock()

    def connect(self) -> None:
        parsed = urlparse(self.url)
        if parsed.scheme != "ws":
            raise ValueError(f"Only loopback ws:// URLs are supported by the stdlib bridge (got {parsed.scheme!r}).")
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 80
        path = parsed.path or "/"
        if parsed.query:
            path += f"?{parsed.query}"

        sock = socket.create_connection((host, port), timeout=self.timeout)
        sock.settimeout(None)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        expected = base64.b64encode(hashlib.sha1((key + WS_GUID).encode("ascii")).digest()).decode("ascii")

        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n"
            f"\r\n"
        )
        sock.sendall(req.encode("ascii"))

        header = b""
        while b"\r\n\r\n" not in header:
            chunk = sock.recv(4096)
            if not chunk:
                sock.close()
                raise ConnectionError("WebSocket handshake closed prematurely.")
            header += chunk
        head, rest = header.split(b"\r\n\r\n", 1)
        self._buf = bytearray(rest)
        head_text = head.decode("iso-8859-1")
        if " 101 " not in head_text.splitlines()[0]:
            sock.close()
            raise ConnectionError(f"WebSocket handshake failed: {head_text.splitlines()[0]}")
        accept_match = re.search(r"(?im)^sec-websocket-accept:\s*(\S+)", head_text)
        if not accept_match or accept_match.group(1).strip() != expected:
            sock.close()
            raise ConnectionError("Invalid Sec-WebSocket-Accept header.")
        self._sock = sock

    def _read_exact(self, n: int) -> bytes:
        assert self._sock is not None
        while len(self._buf) < n:
            chunk = self._sock.recv(max(4096, n - len(self._buf)))
            if not chunk:
                raise ConnectionError("WebSocket connection closed.")
            self._buf.extend(chunk)
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def _send_frame(self, opcode: int, payload: bytes) -> None:
        with self._send_lock:
            if self._sock is None:
                return
            mask = os.urandom(4)
            length = len(payload)
            header = bytearray([0x80 | (opcode & 0x0F)])
            if length < 126:
                header.append(0x80 | length)
            elif length < 65536:
                header.append(0x80 | 126)
                header.extend(struct.pack("!H", length))
            else:
                header.append(0x80 | 127)
                header.extend(struct.pack("!Q", length))
            header.extend(mask)
            masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
            self._sock.sendall(bytes(header) + masked)

    def send_json(self, obj: dict) -> None:
        self._send_frame(0x1, json.dumps(obj, separators=(",", ":")).encode("utf-8"))

    def send_binary(self, payload: bytes) -> None:
        self._send_frame(0x2, payload)

    def recv_message(self) -> tuple[str, str | bytes] | None:
        """Return ('text', str) or ('binary', bytes), or None on clean close."""
        while True:
            b1, b2 = self._read_exact(2)
            opcode = b1 & 0x0F
            masked = (b2 & 0x80) != 0
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._read_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._read_exact(8))[0]
            mask = self._read_exact(4) if masked else None
            payload = self._read_exact(length)
            if mask is not None:
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))

            if opcode == 0x8:
                return None
            if opcode == 0x9:
                self._send_frame(0xA, payload)
                continue
            if opcode == 0xA:
                continue
            if opcode == 0x1:
                return ("text", payload.decode("utf-8"))
            if opcode == 0x2:
                return ("binary", payload)

    def close(self) -> None:
        sock = self._sock
        if sock is not None:
            try:
                self._send_frame(0x8, b"")
            except OSError:
                pass
            self._sock = None
            try:
                sock.close()
            except OSError:
                pass


class WindowsDriveExecutor:
    """Executes real Freefall commands on Windows via Freefall's own unmodified WindowsBackend."""

    def __init__(self, display: DisplayMetrics) -> None:
        self.display = display
        self._backend = None
        self._parse = None
        self._expand = None
        self._mapping_cls = None
        self._available = False
        self._error: str | None = None
        try:
            from freefall.act.events import HeldState, plan_events
            from freefall.act.mapping import Mapping
            from freefall.act.windows import WindowsBackend
            from freefall.commands import parse_line

            self._backend = WindowsBackend()
            self._parse = parse_line
            self._expand = plan_events
            self._mapping_cls = Mapping
            self._held = HeldState()
            self._available = True
        except Exception as exc:  # pragma: no cover - optional runtime dependency
            self._error = str(exc)

    @property
    def available(self) -> bool:
        return self._available

    def execute(self, line: str, frame_size: tuple[int, int] | None) -> tuple[bool, str]:
        if not self._available or self._backend is None or self._parse is None or self._expand is None:
            return False, f"drive executor unavailable: {self._error}"
        try:
            fw, fh = frame_size if frame_size else (self.display.width, self.display.height)
            cmd = self._parse(line, width=fw, height=fh)
            if cmd is None:
                return True, "noop"
            # Handle both Command and Parsed wrapper objects safely.
            target_cmd = getattr(cmd, "command", cmd)
            if target_cmd is None:
                return True, "noop"
            mapping = self._mapping_cls(
                shot_w=fw,
                shot_h=fh,
                origin_x=0.0,
                origin_y=0.0,
                width_pt=float(self.display.width),
                height_pt=float(self.display.height),
                display_id=1,
            )
            events = self._expand(target_cmd, mapping, self._held)
            for ev in events:
                self._backend.post(ev)
            return True, "hid-events"
        except Exception as exc:
            return False, str(exc)


@dataclass
class BridgeState:
    display: DisplayMetrics = field(default_factory=detect_primary_display)
    mode: str = DEFAULT_MODE
    session_id: str | None = None
    frame_size: tuple[int, int] | None = None
    started_at: float = field(default_factory=time.monotonic)
    eye: str | None = None  # "sharingan" | "original" | None
    interactive: bool = False
    executor: WindowsDriveExecutor | None = None

    def clock(self) -> float:
        return round(max(0.0, time.monotonic() - self.started_at), 3)


def build_session_create(display: DisplayMetrics, mode: str = DEFAULT_MODE) -> dict:
    """Build a schema-valid Freefall protocol v1 `session.create` envelope."""
    if mode not in ALLOWED_MODES:
        raise ValueError(f"Invalid mode {mode!r}; expected one of {ALLOWED_MODES}")
    return {
        "type": "session.create",
        "data": {
            "client": "ITACHI-Spatial-Bridge/2.0",
            "platform": "windows",
            "modes": [mode],
            "mode": mode,
            "input_backend": "sendinput" if mode == "drive" else "dry-run",
            "drive_consent": mode == "drive",
            "capabilities": [],
            "displays": [
                {
                    "id": 1,
                    "width_pt": display.width,
                    "height_pt": display.height,
                    "scale": display.scale,
                    "origin": [0, 0],
                }
            ],
        },
    }


def _start_screen_streamer(
    ws: MinimalWebSocketClient,
    state: BridgeState,
    stop: threading.Event,
    max_width: int = 1280,
    fps: float = 2.0,
    quality: int = 68,
) -> threading.Thread | None:
    """Capture the Windows desktop via mss + Pillow and stream changed JPEG frames."""
    try:
        import mss
        from PIL import Image
    except ImportError:
        print("[capture] mss/Pillow not installed; running without live screen frames.", file=sys.stderr)
        return None

    def loop() -> None:
        seq = 0
        last_thumb: bytes | None = None
        last_sent = 0.0
        interval = max(0.15, 1.0 / max(fps, 0.2))
        mss_cls = getattr(mss, "MSS", mss.mss)
        with mss_cls() as sct:
            monitor = sct.monitors[1] if len(sct.monitors) > 1 else sct.monitors[0]
            while not stop.is_set():
                cap_ts = state.clock()
                try:
                    raw = sct.grab(monitor)
                    img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")
                    if img.width > max_width:
                        new_h = max(1, int(img.height * (max_width / img.width)))
                        img = img.resize((max_width, new_h), Image.Resampling.BILINEAR)
                    thumb = img.resize((64, 36)).tobytes()
                    now = time.monotonic()
                    # Send on change, or heartbeat every 4s so the brain always has a fresh frame.
                    if last_thumb is not None and thumb == last_thumb and (now - last_sent) < 4.0:
                        stop.wait(interval)
                        continue
                    last_thumb = thumb
                    buf = io.BytesIO()
                    img.save(buf, format="JPEG", quality=quality)
                    jpeg = buf.getvalue()
                    seq += 1
                    state.frame_size = (img.width, img.height)
                    send_ts = state.clock()
                    ws.send_binary(encode_media_frame(MEDIA_KIND_SCREEN, send_ts, seq, jpeg))
                    ws.send_json(
                        {
                            "type": "media.frame.meta",
                            "data": {
                                "seq": seq,
                                "width": img.width,
                                "height": img.height,
                                "display": 1,
                                "scale": round(img.width / max(state.display.width, 1), 4),
                                "captured": cap_ts,
                            },
                        }
                    )
                    last_sent = now
                except OSError:
                    break
                except Exception as exc:
                    print(f"[capture] frame error: {exc}", file=sys.stderr)
                    break
                stop.wait(interval)

    t = threading.Thread(target=loop, daemon=True, name="freefall-screen-streamer")
    t.start()
    return t


def _start_stdin_steer(ws: MinimalWebSocketClient, stop: threading.Event) -> threading.Thread:
    """Allow typing a command at any time (even mid-task) to steer Freefall."""

    def loop() -> None:
        while not stop.is_set():
            try:
                line = sys.stdin.readline()
            except (OSError, ValueError):
                break
            if not line:
                break
            text = line.strip()
            if not text:
                continue
            if text.lower() in ("/quit", "/exit"):
                stop.set()
                ws.close()
                break
            try:
                ws.send_json({"type": "input.text.append", "data": {"text": text}})
                ws.send_json({"type": "input.audio.end", "data": {}})
                print(f"[you] -> {text}")
            except OSError:
                break

    t = threading.Thread(target=loop, daemon=True, name="freefall-stdin-steer")
    t.start()
    return t


def handle_envelope(
    envelope: dict,
    state: BridgeState,
    spatial_send: Callable[[str], str | None],
    ws_send: Callable[[dict], None] | None = None,
    log: Callable[[str], None] = print,
) -> list[str]:
    """
    Process one incoming Freefall brain-to-client JSON envelope.

    Returns the list of ITACHI Spatial pipe commands emitted.
    """
    ev_type = envelope.get("type", "")
    data = envelope.get("data") or {}
    emitted: list[str] = []

    def emit(cmd: str) -> None:
        emitted.append(cmd)
        spatial_send(cmd)

    if ev_type == "session.created":
        state.session_id = data.get("session")
        log(
            f"[bridge] Freefall session ready: id={state.session_id} "
            f"brain={data.get('brain')} provider={data.get('provider')}"
        )
        if state.eye in ("sharingan", "original"):
            emit(f"eye.{state.eye}")
        return emitted

    if ev_type == "computer.commands":
        cmds = data.get("cmds") or []
        results: list[dict] = []
        for cmd in cmds:
            cmd_id = str(cmd.get("cmd_id", ""))
            line = str(cmd.get("line", ""))
            target = cmd.get("target")
            action = parse_command_line(line, target=target)

            if action.kind == "point":
                sx, sy = scale_point(action.x, action.y, state.frame_size, state.display)
                gx, gy = compute_gaze(sx, sy, state.display)
                emit(format_gaze_command(gx, gy))
                emit(format_point_command(sx, sy, action.wheel))
                via = "overlay" if action.is_draw else "dry-run"
            elif action.kind == "scroll":
                sx, sy = scale_point(action.x, action.y, state.frame_size, state.display)
                emit(format_point_command(sx, sy, action.wheel))
                via = "dry-run"
            elif action.kind == "clear":
                emit("gaze 0.000 0.000")
                via = "overlay"
            else:
                via = "noop"

            ok = True
            error: str | None = None
            if (
                state.mode == "drive"
                and state.executor is not None
                and not action.is_draw
                and action.kind != "clear"
            ):
                ok, info = state.executor.execute(line, state.frame_size)
                if ok:
                    via = info
                else:
                    error = info
                    log(f"[drive] failed `{line}`: {error}")

            entry: dict = {
                "cmd_id": cmd_id,
                "ok": ok,
                "at": state.clock(),
                "observed": {"via": via, "planned": [line]},
            }
            if error:
                entry["error"] = error
            results.append(entry)

        if ws_send is not None and results:
            ws_send({"type": "computer.command.results", "data": {"results": results}})
        return emitted

    if ev_type == "computer.label.updated":
        label = str(data.get("label", ""))
        detail = data.get("detail")
        log(f"[freefall] status: {label}" + (f" ({detail})" if detail else ""))
        return emitted

    if ev_type == "say":
        text = str(data.get("text", "")).strip()
        if text:
            log(f"[freefall] say: {text}")
        return emitted

    if ev_type == "task.updated":
        log(f"[freefall] task: {data.get('status')} — {data.get('title', data.get('task_id', ''))}")
        return emitted

    if ev_type == "confirm.request":
        confirm_id = str(data.get("confirm_id", ""))
        summary = data.get("summary") or data.get("line") or confirm_id
        approved = False
        if state.interactive and sys.stdin.isatty():
            try:
                ans = input(f"[safety] Allow `{summary}`? [y/N]: ").strip().lower()
                approved = ans in ("y", "yes")
            except (EOFError, KeyboardInterrupt):
                approved = False
        else:
            log(f"[safety] confirm.request denied automatically (non-interactive): {summary}")
        if ws_send is not None and confirm_id:
            ws_send(
                {
                    "type": "confirm.reply",
                    "data": {"confirm_id": confirm_id, "approved": approved},
                }
            )
        return emitted

    if ev_type == "live.transcript":
        who = data.get("speaker") or data.get("role") or "voice"
        log(f"[live:{who}] {data.get('text', '')}")
        return emitted

    if ev_type == "error":
        log(f"[freefall:error] {data.get('message') or data}")
        return emitted

    return emitted


def run_bridge(
    ws_url: str = DEFAULT_WS_URL,
    pipe_name: str = DEFAULT_PIPE_NAME,
    mode: str = DEFAULT_MODE,
    eye: str | None = None,
    send_text: str | None = None,
    once: bool = False,
    capture: bool = True,
    fps: float = 2.0,
    interactive: bool = False,
) -> int:
    """Connect to Freefall's WebSocket and bridge screen, input, and ITACHI visuals."""
    display = detect_primary_display()
    spatial = SpatialPipeClient(pipe_name=pipe_name)
    executor = WindowsDriveExecutor(display) if mode == "drive" else None
    if mode == "drive":
        if executor and executor.available:
            print("[drive] Real Windows mouse/keyboard execution enabled via Freefall WindowsBackend.")
        else:
            print("[drive] WARNING: Freefall WindowsBackend unavailable; falling back to visual-only.", file=sys.stderr)

    state = BridgeState(
        display=display,
        mode=mode,
        eye=eye,
        interactive=interactive,
        executor=executor,
    )

    while True:
        ws = MinimalWebSocketClient(ws_url)
        stop = threading.Event()
        try:
            print(f"[bridge] Connecting to Freefall at {ws_url} (mode={mode}, capture={capture})...")
            ws.connect()
            ws.send_json(build_session_create(display, mode=mode))
            cx, cy = get_cursor_pos()
            ws.send_json(
                {
                    "type": "client.state",
                    "data": {
                        "held": [],
                        "frontmost_app": None,
                        "pointer": {"x": cx, "y": cy},
                        "drive_consent": mode == "drive",
                    },
                }
            )
            if capture:
                _start_screen_streamer(ws, state, stop, fps=fps)
                # Give Freefall one frame before sending an initial request.
                if send_text:
                    time.sleep(0.6)
            if send_text:
                ws.send_json({"type": "input.text.append", "data": {"text": send_text}})
                ws.send_json({"type": "input.audio.end", "data": {}})
                print(f"[you] -> {send_text}")
            if interactive and sys.stdin.isatty():
                print("[bridge] Type a command anytime (even mid-task) and press Enter. Type /quit to exit.")
                _start_stdin_steer(ws, stop)

            while not stop.is_set():
                msg = ws.recv_message()
                if msg is None:
                    print("[bridge] Freefall closed the session.")
                    break
                kind, payload = msg
                if kind != "text":
                    continue
                envelope = json.loads(payload)
                handle_envelope(envelope, state, spatial.send, ws_send=ws.send_json)
        except KeyboardInterrupt:
            print("\n[bridge] Stopping.")
            return 0
        except OSError as exc:
            print(f"[bridge] Connection error: {exc}", file=sys.stderr)
        finally:
            stop.set()
            ws.close()

        if once:
            return 1
        time.sleep(2.0)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Non-invasive bridge connecting Freefall to ITACHI Spatial's logo, cursor, screen, and input."
    )
    parser.add_argument("--url", default=DEFAULT_WS_URL, help=f"Freefall WebSocket URL (default: {DEFAULT_WS_URL})")
    parser.add_argument(
        "--pipe",
        default=DEFAULT_PIPE_NAME,
        help=f"ITACHI Spatial control pipe name (default: {DEFAULT_PIPE_NAME})",
    )
    parser.add_argument("--mode", choices=ALLOWED_MODES, default=DEFAULT_MODE, help="Freefall session mode")
    parser.add_argument(
        "--eye",
        choices=("sharingan", "original"),
        default=None,
        help="Optional ITACHI eye style to select on session start",
    )
    parser.add_argument("--send", dest="send_text", default=None, help="Send one initial text request to Freefall")
    parser.add_argument("--once", action="store_true", help="Exit after one connection attempt instead of retrying")
    parser.add_argument("--no-capture", action="store_true", help="Disable live Windows screen streaming")
    parser.add_argument("--fps", type=float, default=2.0, help="Screen capture frame rate (default: 2.0)")
    parser.add_argument("--interactive", action="store_true", help="Enable live mid-task keyboard command steering")
    parser.add_argument(
        "--demo-point",
        nargs=2,
        type=float,
        metavar=("X", "Y"),
        help="Send a single test point/gaze to ITACHI Spatial and exit (no Freefall needed)",
    )
    args = parser.parse_args(argv)

    if args.demo_point:
        display = detect_primary_display()
        x, y = args.demo_point
        gx, gy = compute_gaze(x, y, display)
        spatial = SpatialPipeClient(pipe_name=args.pipe)
        print(f"[demo] gaze -> {spatial.gaze(gx, gy)}")
        print(f"[demo] point -> {spatial.point(x, y, 0)}")
        return 0

    return run_bridge(
        ws_url=args.url,
        pipe_name=args.pipe,
        mode=args.mode,
        eye=args.eye,
        send_text=args.send_text,
        once=args.once,
        capture=not args.no_capture,
        fps=args.fps,
        interactive=args.interactive,
    )


if __name__ == "__main__":
    raise SystemExit(main())
