from __future__ import annotations

import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from sightline.api.auth import SafetyAuthManager
from sightline.api.safety_store import GateControlStore
from sightline.api.security import SECURITY_HEADERS, SlidingWindowRateLimiter
from sightline.domain.spatial import GateStatus
from sightline.engine.pipeline import SpatialTwinEngine
from sightline.web.twin import TWIN_HTML


class SightlineApp:
    def __init__(self) -> None:
        self.auth = SafetyAuthManager()
        self.limiter = SlidingWindowRateLimiter()
        self.engines: dict[str, SpatialTwinEngine] = {
            "metro_concourse": SpatialTwinEngine("metro_concourse"),
            "stadium_exit": SpatialTwinEngine("stadium_exit"),
        }
        all_zones = {
            n.node_id for eng in self.engines.values() for n in eng.nodes
        }
        self.gates = GateControlStore(all_zones)

    def handle_request(
        self,
        method: str,
        raw_path: str,
        body: bytes = b"",
        headers: dict[str, str] | None = None,
        client_ip: str = "127.0.0.1",
    ) -> tuple[int, str, bytes]:
        if not self.limiter.allow(client_ip):
            return 429, "application/json", json.dumps({"error": "Rate limit exceeded"}).encode()
        if len(body) > 1_048_576:
            return 413, "application/json", json.dumps({"error": "Payload exceeds 1 MiB"}).encode()

        parsed = urlparse(raw_path)
        path = parsed.path
        qs = parse_qs(parsed.query)
        hdrs = {k.lower(): v for k, v in (headers or {}).items()}

        if method == "GET" and path == "/":
            return 200, "text/html; charset=utf-8", TWIN_HTML.encode("utf-8")

        if method == "GET" and path == "/api/health":
            return 200, "application/json", json.dumps({"status": "ok"}).encode()

        if method == "GET" and path == "/api/frame":
            venue_id = qs.get("venue", ["metro_concourse"])[0]
            surge = qs.get("surge", ["0"])[0] == "1"
            eng = self.engines.get(venue_id, self.engines["metro_concourse"])
            report = eng.process_frame(self.gates.snapshot(), surge_active=surge)
            alert_map = {z.zone_id: z.alert.value for z in report.zones}
            payload: dict[str, Any] = asdict(report)
            payload["node_coords"] = [
                {"id": n.node_id, "x": n.x, "z": n.z, "alert": alert_map.get(n.node_id, "NOMINAL")}
                for n in eng.nodes
            ]
            payload["audit_log"] = self.gates.audit_log()
            return 200, "application/json", json.dumps(payload).encode()

        if method == "POST" and path == "/api/auth":
            data = json.loads(body.decode("utf-8") or "{}")
            auth_res = self.auth.authenticate(
                str(data.get("username", "")), str(data.get("password", ""))
            )
            if auth_res is None:
                return 401, "application/json", json.dumps({"error": "Invalid credentials"}).encode()
            token, role = auth_res
            return 200, "application/json", json.dumps({"token": token, "role": role.value}).encode()

        if method == "POST" and path == "/api/gate":
            token = hdrs.get("authorization", "").removeprefix("Bearer ").strip()
            verified = self.auth.verify_token(token)
            if verified is None:
                return 401, "application/json", json.dumps({"error": "Unauthorized"}).encode()
            actor, role = verified
            data = json.loads(body.decode("utf-8") or "{}")
            try:
                target = GateStatus(str(data.get("status", "")))
            except ValueError:
                return 400, "application/json", json.dumps({"error": "Invalid gate status"}).encode()
            code, msg = self.gates.set_gate_status(str(data.get("zone_id", "")), target, actor, role)
            return code, "application/json", json.dumps({"message": msg}).encode()

        return 404, "application/json", json.dumps({"error": "Not found"}).encode()


def serve(port: int = 8010) -> None:
    app = SightlineApp()
    print("Sightline 3D Demo Operator Credentials:")
    for user, pwd in app.auth.demo_passwords.items():
        print(f"  {user}: {pwd}")
    print(f"3D Digital Twin running at http://127.0.0.1:{port}")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            self._dispatch("GET", b"")

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length", "0"))
            self._dispatch("POST", self.rfile.read(length))

        def _dispatch(self, method: str, body: bytes) -> None:
            status, ctype, out = app.handle_request(
                method, self.path, body, dict(self.headers), self.client_address[0]
            )
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            for k, v in SECURITY_HEADERS.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, format: str, *args: object) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.serve_forever()