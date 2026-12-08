from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class GateStatus(str, Enum):
    OPEN = "OPEN"
    RESTRICTED = "RESTRICTED"
    LOCKED = "LOCKED"


class AlertLevel(str, Enum):
    NOMINAL = "NOMINAL"
    ELEVATED = "ELEVATED"
    CRITICAL = "CRITICAL"


class Role(str, Enum):
    OBSERVER = "observer"
    SAFETY_OPERATOR = "safety_operator"
    VENUE_COMMANDER = "venue_commander"


@dataclass(frozen=True, slots=True)
class PixelDetection:
    detection_id: str
    u: float
    v: float
    confidence: float = 0.95


@dataclass(frozen=True, slots=True)
class TrackedEntity:
    track_id: str
    x: float
    z: float
    vx: float
    vz: float
    speed_mps: float
    zone_id: str


@dataclass(frozen=True, slots=True)
class VenueNode:
    node_id: str
    label: str
    x: float
    z: float
    capacity: int
    is_exit: bool = False


@dataclass(frozen=True, slots=True)
class VenueEdge:
    src: str
    dst: str
    distance_m: float


@dataclass(frozen=True, slots=True)
class ZoneForecast:
    zone_id: str
    label: str
    current_count: int
    predicted_count_30s: int
    density_ratio: float
    predicted_density_ratio: float
    alert: AlertLevel
    gate_status: GateStatus


@dataclass(frozen=True, slots=True)
class EvacuationRoute:
    from_zone: str
    target_exit: str
    waypoints: tuple[str, ...]
    estimated_seconds: float
    baseline_seconds: float


@dataclass(frozen=True, slots=True)
class SpatialFrameReport:
    venue_id: str
    frame_index: int
    total_entities: int
    critical_zones: int
    avg_clearance_seconds: float
    baseline_clearance_seconds: float
    clearance_gain_pct: float
    latency_ms: float
    entities: tuple[TrackedEntity, ...]
    zones: tuple[ZoneForecast, ...]
    routes: tuple[EvacuationRoute, ...]