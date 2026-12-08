from __future__ import annotations

import math

from sightline.domain.spatial import TrackedEntity, VenueNode


class _KalmanTrack:
    def __init__(self, track_id: str, x: float, z: float) -> None:
        self.track_id = track_id
        self.state = [x, z, 0.0, 0.0]  # [x, z, vx, vz]
        self.cov = [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 1.0, 0.0, 0.0],
            [0.0, 0.0, 2.0, 0.0],
            [0.0, 0.0, 0.0, 2.0],
        ]
        self.missed = 0

    def predict(self, dt: float) -> None:
        x, z, vx, vz = self.state
        self.state = [x + vx * dt, z + vz * dt, vx, vz]
        for i in range(4):
            self.cov[i][i] += 0.15

    def update(self, meas_x: float, meas_z: float) -> None:
        # Innovation y = z - Hx where H observes [x, z]
        yx = meas_x - self.state[0]
        yz = meas_z - self.state[1]
        r_noise = 0.25
        kx_pos = self.cov[0][0] / (self.cov[0][0] + r_noise)
        kz_pos = self.cov[1][1] / (self.cov[1][1] + r_noise)
        kx_vel = 0.45
        kz_vel = 0.45

        self.state[0] += kx_pos * yx
        self.state[1] += kz_pos * yz
        self.state[2] += kx_vel * yx
        self.state[3] += kz_vel * yz

        self.cov[0][0] *= 1.0 - kx_pos
        self.cov[1][1] *= 1.0 - kz_pos
        self.missed = 0


def _nearest_zone(x: float, z: float, nodes: list[VenueNode]) -> str:
    if not nodes:
        return "UNASSIGNED"
    best = min(nodes, key=lambda n: (n.x - x) ** 2 + (n.z - z) ** 2)
    return best.node_id


class MultiObjectKalmanTracker:
    """Maintains persistent 3D floor trajectories using a 4D linear Kalman filter."""

    def __init__(self, gate_radius_m: float = 3.5) -> None:
        self._gate_sq = gate_radius_m * gate_radius_m
        self._tracks: list[_KalmanTrack] = []
        self._next_id = 1

    def step(
        self,
        floor_points: list[tuple[float, float]],
        nodes: list[VenueNode],
        dt: float = 0.5,
    ) -> list[TrackedEntity]:
        for tr in self._tracks:
            tr.predict(dt)

        unmatched_tracks = set(range(len(self._tracks)))
        unmatched_pts = set(range(len(floor_points)))

        # Greedy minimum-distance association within Kalman gate
        pairs: list[tuple[float, int, int]] = []
        for ti, tr in enumerate(self._tracks):
            for pi, (px, pz) in enumerate(floor_points):
                dist_sq = (tr.state[0] - px) ** 2 + (tr.state[1] - pz) ** 2
                if dist_sq <= self._gate_sq:
                    pairs.append((dist_sq, ti, pi))
        pairs.sort(key=lambda item: item[0])

        for _, ti, pi in pairs:
            if ti in unmatched_tracks and pi in unmatched_pts:
                px, pz = floor_points[pi]
                self._tracks[ti].update(px, pz)
                unmatched_tracks.remove(ti)
                unmatched_pts.remove(pi)

        for ti in unmatched_tracks:
            self._tracks[ti].missed += 1

        self._tracks = [tr for tr in self._tracks if tr.missed <= 3]

        for pi in sorted(unmatched_pts):
            px, pz = floor_points[pi]
            self._tracks.append(_KalmanTrack(f"TRK-{self._next_id:04d}", px, pz))
            self._next_id += 1

        out: list[TrackedEntity] = []
        for tr in self._tracks:
            x, z, vx, vz = tr.state
            speed = math.hypot(vx, vz)
            out.append(
                TrackedEntity(
                    track_id=tr.track_id,
                    x=round(x, 2),
                    z=round(z, 2),
                    vx=round(vx, 2),
                    vz=round(vz, 2),
                    speed_mps=round(speed, 2),
                    zone_id=_nearest_zone(x, z, nodes),
                )
            )
        return out