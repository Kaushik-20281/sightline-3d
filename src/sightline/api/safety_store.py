from __future__ import annotations

import threading
import time

from sightline.domain.spatial import GateStatus, Role

_GATE_TRANSITIONS: dict[GateStatus, set[GateStatus]] = {
    GateStatus.OPEN: {GateStatus.RESTRICTED, GateStatus.LOCKED},
    GateStatus.RESTRICTED: {GateStatus.OPEN, GateStatus.LOCKED},
    GateStatus.LOCKED: {GateStatus.RESTRICTED},
}


class GateControlStore:
    """Thread-safe Gate FSM enforcing RBAC and preventing invalid lock transitions."""

    def __init__(self, valid_zones: set[str]) -> None:
        self._lock = threading.Lock()
        self._states: dict[str, GateStatus] = {z: GateStatus.OPEN for z in valid_zones}
        self._audit: list[dict[str, object]] = []

    def snapshot(self) -> dict[str, GateStatus]:
        with self._lock:
            return dict(self._states)

    def set_gate_status(
        self, zone_id: str, target: GateStatus, actor: str, role: Role
    ) -> tuple[int, str]:
        if role is Role.OBSERVER:
            return 403, "Observer role is read-only."
        if target is GateStatus.LOCKED and role is not Role.VENUE_COMMANDER:
            return 403, "Only venue_commander may lock a gate."

        with self._lock:
            current = self._states.get(zone_id)
            if current is None:
                return 404, f"Zone {zone_id} not found."
            if target not in _GATE_TRANSITIONS[current]:
                return 409, f"Invalid gate transition: {current.value} -> {target.value}"
            self._states[zone_id] = target
            self._audit.append(
                {
                    "ts": round(time.time(), 2),
                    "zone_id": zone_id,
                    "actor": actor,
                    "status": target.value,
                }
            )
        return 200, target.value

    def audit_log(self) -> list[dict[str, object]]:
        with self._lock:
            return list(self._audit[-100:])