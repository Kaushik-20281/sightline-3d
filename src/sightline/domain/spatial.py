from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class GateStatus(StrEnum):
    OPEN = "OPEN"
    RESTRICTED = "RESTRICTED"
    LOCKED = "LOCKED"


class AlertLevel(StrEnum):
    NOMINAL = "NOMINAL"
    ELEVATED = "ELEVATED"
    CRITICAL = "CRITICAL"


class Role(StrEnum):
    OBSERVER = "observer"
    SAFETY_OPERATOR = "safety_operator"
    VENUE_COMMANDER = "venue_commander"
