from __future__ import annotations

import unittest

from sightline.domain.spatial import GateStatus
from sightline.engine.pipeline import SpatialTwinEngine
from sightline.engine.projector import HomographyProjector


class TestSpatialEngine(unittest.TestCase):
    def test_homography_roundtrip_and_validation(self) -> None:
        px = ((100.0, 100.0), (900.0, 100.0), (1100.0, 700.0), (50.0, 700.0))
        wd = ((-20.0, 30.0), (20.0, 30.0), (20.0, 0.0), (-20.0, 0.0))
        proj = HomographyProjector(px, wd)
        u, v = proj.project_to_pixel(6.5, 14.2)
        x_back, z_back = proj.project_to_floor(u, v)
        self.assertAlmostEqual(x_back, 6.5, places=2)
        self.assertAlmostEqual(z_back, 14.2, places=2)

        with self.assertRaises(ValueError):
            HomographyProjector(px[:3], wd[:3])

    def test_multiframe_kalman_tracking_and_locked_exit_rerouting(self) -> None:
        engine = SpatialTwinEngine("metro_concourse")
        gates = {n.node_id: GateStatus.OPEN for n in engine.nodes}
        gates["EXIT_ALPHA"] = GateStatus.LOCKED

        engine.process_frame(gates, agent_count=40, surge_active=False)
        report = engine.process_frame(gates, agent_count=40, surge_active=True)
        occluded = engine.process_frame(gates, detections=[])

        self.assertGreater(report.total_entities, 0)
        self.assertEqual(occluded.total_entities, report.total_entities)
        for route in report.routes:
            self.assertNotEqual(route.target_exit, "EXIT_ALPHA")
            self.assertEqual(route.target_exit, "EXIT_BETA")


if __name__ == "__main__":
    unittest.main()
