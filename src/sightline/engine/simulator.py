from __future__ import annotations

import math

from sightline.domain.spatial import PixelDetection
from sightline.engine.projector import HomographyProjector


def generate_synthetic_detections(
    projector: HomographyProjector,
    width_m: float,
    depth_m: float,
    frame_idx: int,
    agent_count: int = 48,
    surge_active: bool = False,
) -> list[PixelDetection]:
    """Deterministic multi-agent crowd stream projected into 2D camera pixel coordinates."""
    detections: list[PixelDetection] = []
    half_w = width_m * 0.44
    for i in range(agent_count):
        phase = (i * 0.61803398875) * 2.0 * math.pi
        t = frame_idx * 0.12
        if surge_active and i < int(agent_count * 0.65):
            # Converge toward south-east bottleneck zone
            x = 10.0 + 4.5 * math.cos(t + phase)
            z = 4.0 + 3.5 * math.sin(t + phase)
        else:
            x = half_w * math.sin(t * 0.7 + phase)
            z = (depth_m * 0.5) + (depth_m * 0.38) * math.cos(t * 0.5 + phase * 1.3)
        u, v = projector.project_to_pixel(x, z)
        detections.append(PixelDetection(detection_id=f"DET-{i:04d}", u=u, v=v, confidence=0.96))
    return detections