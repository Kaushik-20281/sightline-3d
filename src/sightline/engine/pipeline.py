from __future__ import annotations

import time

from sightline.data.venues import VENUES
from sightline.domain.spatial import (
    AlertLevel,
    GateStatus,
    PixelDetection,
    SpatialFrameReport,
    VenueEdge,
    VenueNode,
)
from sightline.engine.forecaster import forecast_zone_congestion
from sightline.engine.projector import HomographyProjector
from sightline.engine.router import compute_dynamic_routes
from sightline.engine.simulator import generate_synthetic_detections
from sightline.engine.tracker import MultiObjectKalmanTracker


class SpatialTwinEngine:
    """Orchestrates Homography -> Kalman Tracking -> Density Forecast -> Dynamic Dijkstra."""

    def __init__(self, venue_id: str = "metro_concourse") -> None:
        self.venue_id = venue_id
        venue = VENUES.get(venue_id, VENUES["metro_concourse"])
        self.width_m = float(venue["width_m"])  # type: ignore[arg-type]
        self.depth_m = float(venue["depth_m"])  # type: ignore[arg-type]
        self.nodes: list[VenueNode] = list(venue["nodes"])  # type: ignore[call-overload]
        self.edges: list[VenueEdge] = list(venue["edges"])  # type: ignore[call-overload]
        pixel_quad: tuple[tuple[float, float], ...] = venue["pixel_quad"]  # type: ignore[assignment]
        world_quad: tuple[tuple[float, float], ...] = venue["world_quad"]  # type: ignore[assignment]
        self.projector = HomographyProjector(pixel_quad, world_quad)
        self.tracker = MultiObjectKalmanTracker()
        self.frame_index = 0

    def process_frame(
        self,
        gate_states: dict[str, GateStatus],
        detections: list[PixelDetection] | None = None,
        agent_count: int = 48,
        surge_active: bool = False,
    ) -> SpatialFrameReport:
        t0 = time.perf_counter()
        self.frame_index += 1
        dets = (
            detections
            if detections is not None
            else generate_synthetic_detections(
                self.projector,
                self.width_m,
                self.depth_m,
                self.frame_index,
                agent_count=agent_count,
                surge_active=surge_active,
            )
        )

        floor_pts = [self.projector.project_to_floor(d.u, d.v) for d in dets]
        entities = self.tracker.step(floor_pts, self.nodes, dt=0.5)
        forecasts = forecast_zone_congestion(entities, self.nodes, gate_states, horizon_sec=30.0)
        routes, avg_dyn, avg_base, gain_pct = compute_dynamic_routes(
            self.nodes, self.edges, forecasts, gate_states
        )
        critical_count = sum(1 for f in forecasts if f.alert is AlertLevel.CRITICAL)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)

        return SpatialFrameReport(
            venue_id=self.venue_id,
            frame_index=self.frame_index,
            total_entities=len(entities),
            critical_zones=critical_count,
            avg_clearance_seconds=avg_dyn,
            baseline_clearance_seconds=avg_base,
            clearance_gain_pct=gain_pct,
            latency_ms=latency_ms,
            entities=tuple(entities),
            zones=tuple(forecasts),
            routes=tuple(routes),
        )