from __future__ import annotations

import json
import sys
import threading
import unittest
from unittest.mock import patch

from sightline.__main__ import main
from sightline.api.server import SightlineApp


class TestSightlineSafetyAPI(unittest.TestCase):
    def test_public_endpoints_guards_and_cli(self) -> None:
        app = SightlineApp()

        st_ui, ctype, _ = app.handle_request("GET", "/")
        self.assertEqual(st_ui, 200)
        self.assertIn("text/html", ctype)

        st_hp, _, _ = app.handle_request("GET", "/api/health")
        self.assertEqual(st_hp, 200)

        st_frame, _, frame_body = app.handle_request("GET", "/api/frame?venue=metro_concourse&surge=1")
        self.assertEqual(st_frame, 200)
        frame_data = json.loads(frame_body)
        self.assertEqual(frame_data["venue_id"], "metro_concourse")
        self.assertGreater(frame_data["total_entities"], 0)

        st_404, _, _ = app.handle_request("GET", "/api/unknown")
        self.assertEqual(st_404, 404)

        st_413, _, _ = app.handle_request("POST", "/api/auth", b"x" * 1_100_000)
        self.assertEqual(st_413, 413)

        st_401, _, _ = app.handle_request(
            "POST",
            "/api/auth",
            json.dumps({"username": "commander-demo", "password": "wrong"}).encode(),
        )
        self.assertEqual(st_401, 401)

        with patch.object(sys, "argv", ["sightline", "--cli", "--surge"]):
            main()
        with patch.object(sys, "argv", ["sightline", "--benchmark"]):
            main()

    def test_rbac_and_25_thread_gate_lock_race(self) -> None:
        app = SightlineApp()

        _, _, op_body = app.handle_request(
            "POST",
            "/api/auth",
            json.dumps(
                {"username": "operator-demo", "password": app.auth.demo_passwords["operator-demo"]}
            ).encode(),
        )
        op_token = json.loads(op_body)["token"]

        _, _, cmd_body = app.handle_request(
            "POST",
            "/api/auth",
            json.dumps(
                {"username": "commander-demo", "password": app.auth.demo_passwords["commander-demo"]}
            ).encode(),
        )
        cmd_token = json.loads(cmd_body)["token"]

        st_forbidden, _, _ = app.handle_request(
            "POST",
            "/api/gate",
            json.dumps({"zone_id": "EXIT_ALPHA", "status": "LOCKED"}).encode(),
            {"Authorization": f"Bearer {op_token}"},
        )
        self.assertEqual(st_forbidden, 403)

        codes: list[int] = []
        lock = threading.Lock()

        def worker() -> None:
            code, _, _ = app.handle_request(
                "POST",
                "/api/gate",
                json.dumps({"zone_id": "EXIT_ALPHA", "status": "LOCKED"}).encode(),
                {"Authorization": f"Bearer {cmd_token}"},
            )
            with lock:
                codes.append(code)

        threads = [threading.Thread(target=worker) for _ in range(25)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(codes.count(200), 1)
        self.assertEqual(codes.count(409), 24)


if __name__ == "__main__":
    unittest.main()
