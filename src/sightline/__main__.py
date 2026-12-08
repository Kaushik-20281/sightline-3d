from __future__ import annotations

import argparse
import time
import tracemalloc

from sightline.api.server import serve
from sightline.domain.spatial import GateStatus
from sightline.engine.pipeline import SpatialTwinEngine


def run_benchmarks() -> None:
    print("Tracked Agents | Frame Latency (ms) | Simulated FPS | Peak Memory (MiB)")
    print("-" * 72)
    for count in (100, 500, 2000):
        engine = SpatialTwinEngine("metro_concourse")
        gates = {n.node_id: GateStatus.OPEN for n in engine.nodes}
        tracemalloc.start()
        t0 = time.perf_counter()
        engine.process_frame(gates, agent_count=count, surge_active=True)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        fps = 1000.0 / max(0.001, elapsed_ms)
        print(f"{count:>14} | {elapsed_ms:>18.2f} | {fps:>13.1f} | {peak_bytes / 1048576:>17.2f}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Sightline 3D Spatial Twin CLI & Server")
    parser.add_argument("--cli", action="store_true", help="Run single-frame CLI simulation")
    parser.add_argument("--venue", default="metro_concourse", help="Venue ID")
    parser.add_argument("--surge", action="store_true", help="Trigger crowd surge scenario")
    parser.add_argument("--benchmark", action="store_true", help="Run latency & memory benchmarks")
    parser.add_argument("--port", type=int, default=8010, help="HTTP server port")
    args = parser.parse_args()

    if args.benchmark:
        run_benchmarks()
        return

    if args.cli:
        engine = SpatialTwinEngine(args.venue)
        gates = {n.node_id: GateStatus.OPEN for n in engine.nodes}
        report = engine.process_frame(gates, agent_count=64, surge_active=args.surge)
        print(
            f"Venue: {report.venue_id} | Entities: {report.total_entities} | "
            f"Critical Zones: {report.critical_zones} | Clearance Gain: {report.clearance_gain_pct}% | "
            f"Latency: {report.latency_ms} ms"
        )
        for r in report.routes:
            print(f"  Route {r.from_zone} -> {' -> '.join(r.waypoints)} ({r.estimated_seconds}s)")
        return

    serve(port=args.port)


if __name__ == "__main__":
    main()