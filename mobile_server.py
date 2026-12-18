"""
Crazy Eights Mobile Server — Play Solo (AI) or Multiplayer Rooms (2, 3, or 4 Humans) over Wi-Fi!
Serves ./mobile static PWA files AND the /api/rooms/* multiplayer endpoints on port 8080.
"""

from __future__ import annotations

import http.server
import json
import os
import socket
import socketserver
import sys
from urllib.parse import parse_qs, urlparse

PORT = 8080
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MOBILE_DIR = os.path.join(BASE_DIR, "mobile")

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from room_manager import RoomManager

ROOMS = RoomManager()


def get_lan_ip() -> str:
    """Finds the machine's preferred LAN IPv4 address (prefers 192.168.x.x / 10.x.x.x)."""
    candidates: list[str] = []
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith("127.") and not ip.startswith("169.254."):
                candidates.append(ip)
    except Exception:
        pass

    for prefix in ("192.168.", "10.", "172."):
        for ip in candidates:
            if ip.startswith(prefix):
                return ip

    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


class CrazyEightsHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=MOBILE_DIR, **kwargs)

    def log_message(self, format: str, *args) -> None:
        # Suppress noisy polling logs; keep errors visible
        if args and isinstance(args[0], str) and "/state" in args[0]:
            return
        super().log_message(format, *args)

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.end_headers()

    def _send_json(self, data: dict, status: int = 200) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > 65536:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/ping":
            self._send_json({"ok": True, "lanIp": get_lan_ip(), "port": PORT})
            return

        if parsed.path.startswith("/api/rooms/"):
            parts = [p for p in parsed.path.split("/") if p]
            # /api/rooms/{code}/state
            if len(parts) == 4 and parts[3] == "state":
                code = parts[2]
                qs = parse_qs(parsed.query)
                pid = (qs.get("playerId") or [""])[0]
                v_raw = (qs.get("v") or [None])[0]
                since_v = int(v_raw) if (v_raw and v_raw.isdigit()) else None
                data, err = ROOMS.get_state(code, pid, since_v)
                if err:
                    self._send_json({"error": err}, status=404)
                else:
                    self._send_json(data)
                return

            self._send_json({"error": "Unknown API endpoint"}, status=404)
            return

        super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        body = self._read_json()

        if parsed.path == "/api/rooms/create":
            name = str(body.get("name", ""))
            try:
                max_p = int(body.get("maxPlayers", 4))
            except (TypeError, ValueError):
                max_p = 4
            data, err = ROOMS.create_room(name, max_p)
            if err:
                self._send_json({"error": err}, status=400)
            else:
                self._send_json(data)
            return

        if parsed.path == "/api/rooms/join":
            code = str(body.get("code", ""))
            name = str(body.get("name", ""))
            data, err = ROOMS.join_room(code, name)
            if err:
                self._send_json({"error": err}, status=400)
            else:
                self._send_json(data)
            return

        parts = [p for p in parsed.path.split("/") if p]
        # /api/rooms/{code}/{action}
        if len(parts) == 4 and parts[0] == "api" and parts[1] == "rooms":
            code = parts[2]
            action = parts[3]
            pid = str(body.get("playerId", ""))

            if action == "start":
                data, err = ROOMS.start_game(code, pid)
            elif action == "play":
                data, err = ROOMS.play_card(
                    code, pid, str(body.get("suit", "")), str(body.get("rank", ""))
                )
            elif action == "suit":
                data, err = ROOMS.choose_suit(code, pid, str(body.get("suit", "")))
            elif action == "draw":
                data, err = ROOMS.draw_card(code, pid)
            elif action == "pass":
                data, err = ROOMS.pass_turn(code, pid)
            elif action == "next-round":
                data, err = ROOMS.next_round(code, pid)
            elif action == "reset":
                data, err = ROOMS.reset_match(code, pid)
            elif action == "leave":
                self._send_json(ROOMS.leave_room(code, pid))
                return
            else:
                self._send_json({"error": "Unknown action"}, status=404)
                return

            if err:
                self._send_json({"error": err}, status=400)
            else:
                self._send_json(data)
            return

        self._send_json({"error": "Unknown API endpoint"}, status=404)


class ReusableTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    ip = get_lan_ip()

    with ReusableTCPServer(("0.0.0.0", port), CrazyEightsHandler) as httpd:
        print("=" * 60)
        print("  Crazy Eights Mobile + Multiplayer Rooms Server RUNNING!")
        print(f"  Players on your Wi-Fi open on their phone:")
        print(f"    http://{ip}:{port}")
        print(f"  Preview on this PC:")
        print(f"    http://localhost:{port}")
        print("  Supports 2, 3, or 4 Human Players in Private Rooms!")
        print("  Press Ctrl+C to stop.")
        print("=" * 60, flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")


if __name__ == "__main__":
    main()
