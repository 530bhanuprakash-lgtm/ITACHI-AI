"""End-to-end unit tests for the non-invasive Freefall <-> ITACHI Spatial bridge."""

from __future__ import annotations

import base64
import hashlib
import json
import socket
import struct
import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bridge
import consent
import tempfile


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("EOF")
        buf.extend(chunk)
    return bytes(buf)


def _ws_read_json(sock: socket.socket) -> dict:
    b1, b2 = _recv_exact(sock, 2)
    masked = (b2 & 0x80) != 0
    length = b2 & 0x7F
    if length == 126:
        length = struct.unpack("!H", _recv_exact(sock, 2))[0]
    elif length == 127:
        length = struct.unpack("!Q", _recv_exact(sock, 8))[0]
    mask = _recv_exact(sock, 4) if masked else None
    payload = _recv_exact(sock, length)
    if mask is not None:
        payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    return json.loads(payload.decode("utf-8"))


def _ws_send_json(sock: socket.socket, obj: dict) -> None:
    payload = json.dumps(obj).encode("utf-8")
    header = bytearray([0x81])
    if len(payload) < 126:
        header.append(len(payload))
    elif len(payload) < 65536:
        header.append(126)
        header.extend(struct.pack("!H", len(payload)))
    else:
        header.append(127)
        header.extend(struct.pack("!Q", len(payload)))
    sock.sendall(bytes(header) + payload)


class TestCommandParsing(unittest.TestCase):
    def test_click_uses_target_when_present(self) -> None:
        act = bridge.parse_command_line("click 10 20", target={"x": 640, "y": 360})
        self.assertEqual(act.kind, "point")
        self.assertEqual((act.x, act.y), (640.0, 360.0))
        self.assertFalse(act.is_draw)

    def test_draw_highlight_without_target(self) -> None:
        act = bridge.parse_command_line('highlight 100 200 300 40 "Search"')
        self.assertEqual(act.kind, "point")
        self.assertEqual((act.x, act.y), (100.0, 200.0))
        self.assertTrue(act.is_draw)

    def test_scroll_direction(self) -> None:
        act = bridge.parse_command_line("scroll 500 400 0 120")
        self.assertEqual(act.kind, "scroll")
        self.assertEqual((act.x, act.y, act.wheel), (500.0, 400.0, 1))

    def test_clear(self) -> None:
        act = bridge.parse_command_line("clear")
        self.assertEqual(act.kind, "clear")


class TestGeometry(unittest.TestCase):
    def test_scale_and_gaze(self) -> None:
        disp = bridge.DisplayMetrics(width=1920, height=1080)
        sx, sy = bridge.scale_point(640, 360, (1280, 720), disp)
        self.assertEqual((sx, sy), (960.0, 540.0))
        gx, gy = bridge.compute_gaze(sx, sy, disp)
        self.assertEqual((gx, gy), (0.0, 0.0))

    def test_gaze_clamps(self) -> None:
        disp = bridge.DisplayMetrics(width=1000, height=1000)
        self.assertEqual(bridge.compute_gaze(-50, 1500, disp), (-1.0, 1.0))


class TestEnvelopeHandling(unittest.TestCase):
    def test_commands_emit_itachi_gaze_and_point_and_ack(self) -> None:
        sent_pipe: list[str] = []
        sent_ws: list[dict] = []
        state = bridge.BridgeState(display=bridge.DisplayMetrics(1920, 1080), mode="dry-run")

        emitted = bridge.handle_envelope(
            {
                "type": "computer.commands",
                "data": {
                    "cmds": [
                        {"cmd_id": "0001", "line": "click 960 540", "target": {"x": 960, "y": 540}},
                        {"cmd_id": "0002", "line": "circle 480 270 40"},
                    ]
                },
            },
            state,
            spatial_send=lambda c: sent_pipe.append(c) or "ok",
            ws_send=sent_ws.append,
        )

        self.assertEqual(
            emitted,
            ["gaze 0.000 0.000", "point 960.0 540.0 0", "gaze -0.500 -0.500", "point 480.0 270.0 0"],
        )
        self.assertEqual(sent_pipe, emitted)
        self.assertEqual(len(sent_ws), 1)
        self.assertEqual(sent_ws[0]["type"], "computer.command.results")
        res = sent_ws[0]["data"]["results"]
        self.assertEqual(res[0]["observed"]["via"], "dry-run")
        self.assertEqual(res[1]["observed"]["via"], "overlay")

    def test_confirm_request_auto_denied(self) -> None:
        sent_ws: list[dict] = []
        state = bridge.BridgeState()
        bridge.handle_envelope(
            {"type": "confirm.request", "data": {"confirm_id": "c-42", "summary": "delete file"}},
            state,
            spatial_send=lambda _: "ok",
            ws_send=sent_ws.append,
            log=lambda _: None,
        )
        self.assertEqual(
            sent_ws,
            [{"type": "confirm.reply", "data": {"confirm_id": "c-42", "approved": False}}],
        )


class TestLoopbackWebSocketEndToEnd(unittest.TestCase):
    def test_mock_freefall_brain_roundtrip(self) -> None:
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        port = srv.getsockname()[1]
        received: list[dict] = []

        def server_fn() -> None:
            conn, _ = srv.accept()
            with conn:
                head = b""
                while b"\r\n\r\n" not in head:
                    head += conn.recv(4096)
                key = [
                    line.split(":", 1)[1].strip()
                    for line in head.decode("iso-8859-1").splitlines()
                    if line.lower().startswith("sec-websocket-key:")
                ][0]
                accept = base64.b64encode(hashlib.sha1((key + bridge.WS_GUID).encode("ascii")).digest()).decode("ascii")
                conn.sendall(
                    (
                        "HTTP/1.1 101 Switching Protocols\r\n"
                        "Upgrade: websocket\r\n"
                        "Connection: Upgrade\r\n"
                        f"Sec-WebSocket-Accept: {accept}\r\n\r\n"
                    ).encode("ascii")
                )
                received.append(_ws_read_json(conn))  # session.create
                _ws_send_json(
                    conn,
                    {
                        "type": "session.created",
                        "data": {"session": "s_test", "brain": "mock/0.3", "provider": "fake:demo"},
                    },
                )
                _ws_send_json(
                    conn,
                    {
                        "type": "computer.commands",
                        "data": {"cmds": [{"cmd_id": "1", "line": "click 100 200", "target": {"x": 100, "y": 200}}]},
                    },
                )
                received.append(_ws_read_json(conn))  # computer.command.results
                conn.sendall(b"\x88\x00")  # close

        t = threading.Thread(target=server_fn, daemon=True)
        t.start()
        try:
            ws = bridge.MinimalWebSocketClient(f"ws://127.0.0.1:{port}/v1/session")
            ws.connect()
            state = bridge.BridgeState(display=bridge.DisplayMetrics(1920, 1080), eye="sharingan")
            ws.send_json(bridge.build_session_create(state.display))
            pipe_cmds: list[str] = []
            while (msg := ws.recv_message()) is not None:
                if msg[0] == "text":
                    bridge.handle_envelope(
                        json.loads(msg[1]),
                        state,
                        spatial_send=lambda c: pipe_cmds.append(c) or "ok",
                        ws_send=ws.send_json,
                        log=lambda _: None,
                    )
            ws.close()
        finally:
            srv.close()
            t.join(timeout=2)

        self.assertEqual(received[0]["type"], "session.create")
        self.assertEqual(received[0]["data"]["platform"], "windows")
        self.assertEqual(received[1]["type"], "computer.command.results")
        self.assertIn("eye.sharingan", pipe_cmds)
        self.assertIn("point 100.0 200.0 0", pipe_cmds)


class TestConsentGate(unittest.TestCase):
    def test_prompts_once_and_reasks_on_new_provider_or_drive(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "freefall-consent.json"
            ok, _ = consent.check_consent("gemini:2.5-flash", "dry-run", path=p, ask=lambda _: "n")
            self.assertFalse(ok)
            ok, _ = consent.check_consent("gemini:2.5-flash", "dry-run", path=p, ask=lambda _: "y")
            self.assertTrue(ok)
            # Same provider + dry-run does NOT re-ask.
            asked = []
            ok, reason = consent.check_consent(
                "gemini:2.5-flash", "dry-run", path=p, ask=lambda q: (asked.append(q), "n")[1]
            )
            self.assertTrue(ok)
            self.assertEqual(asked, [])
            self.assertEqual(reason, "previously accepted")
            # Elevating to drive mode DOES re-ask for keyboard/mouse access.
            ok, _ = consent.check_consent("gemini:2.5-flash", "drive", path=p, ask=lambda _: "y")
            self.assertTrue(ok)
            # Switching provider DOES re-ask.
            ok, _ = consent.check_consent("openai:gpt-5", "drive", path=p, ask=lambda _: "n")
            self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
