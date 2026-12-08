from __future__ import annotations

import json
import threading
import unittest

from sightline.api.server import SightlineApp


class TestSightlineSafetyAPI(unittest.TestCase):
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

        # Operator cannot lock an exit (403)
        st_forbidden, _, _ = app.handle_request(
            "POST",
            "/api/gate",
            json.dumps({"zone_id": "EXIT_ALPHA", "status": "LOCKED"}).encode(),
            {"Authorization": f"Bearer {op_token}"},
        )
        self.assertEqual(st_forbidden, 403)

        # 25 concurrent commander lock attempts -> 1 succeeds (200), 24 get 409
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