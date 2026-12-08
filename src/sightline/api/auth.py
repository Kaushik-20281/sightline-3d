from __future__ import annotations

import hashlib
import hmac
import secrets
import time

from sightline.domain.spatial import Role


class SafetyAuthManager:
    def __init__(self, secret_key: str | None = None) -> None:
        self._secret = (secret_key or secrets.token_hex(32)).encode("utf-8")
        self._users: dict[str, tuple[bytes, bytes, Role]] = {}
        self.demo_passwords: dict[str, str] = {}
        for user, role in (
            ("operator-demo", Role.SAFETY_OPERATOR),
            ("commander-demo", Role.VENUE_COMMANDER),
        ):
            pwd = secrets.token_urlsafe(12)
            self.register_user(user, pwd, role)
            self.demo_passwords[user] = pwd

    def register_user(self, username: str, password: str, role: Role) -> None:
        salt = secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
        self._users[username] = (salt, digest, role)

    def authenticate(self, username: str, password: str) -> tuple[str, Role] | None:
        rec = self._users.get(username)
        if rec is None:
            return None
        salt, expected, role = rec
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
        if not hmac.compare_digest(actual, expected):
            return None
        exp = int(time.time()) + 3600
        payload = f"{username}:{role.value}:{exp}"
        sig = hmac.new(self._secret, payload.encode("utf-8"), hashlib.sha256).hexdigest()
        return f"{payload}:{sig}", role

    def verify_token(self, token: str) -> tuple[str, Role] | None:
        parts = token.split(":")
        if len(parts) != 4:
            return None
        username, role_str, exp_str, sig = parts
        try:
            exp = int(exp_str)
            role = Role(role_str)
        except ValueError:
            return None
        if exp < int(time.time()):
            return None
        payload = f"{username}:{role.value}:{exp}"
        expected = hmac.new(self._secret, payload.encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        return username, role