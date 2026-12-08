from __future__ import annotations

import heapq

from sightline.domain.spatial import (
    EvacuationRoute,
    GateStatus,
    VenueEdge,
    VenueNode,
    ZoneForecast,
)


def compute_dynamic_routes(
    nodes: list[VenueNode],
    edges: list[VenueEdge],
    forecasts: list[ZoneForecast],
    gate_states: dict[str, GateStatus],
) -> tuple[list[EvacuationRoute], float, float, float]:
    """Computes congestion-aware Dijkstra exit routes vs. static shortest-path baseline."""
    density_map = {f.zone_id: f.predicted_density_ratio for f in forecasts}
    exits = [
        n.node_id
        for n in nodes
        if n.is_exit and gate_states.get(n.node_id, GateStatus.OPEN) is not GateStatus.LOCKED
    ]

    adj: dict[str, list[tuple[str, float, float]]] = {n.node_id: [] for n in nodes}
    for e in edges:
        for u, v in ((e.src, e.dst), (e.dst, e.src)):
            if gate_states.get(v, GateStatus.OPEN) is GateStatus.LOCKED:
                continue
            rho = density_map.get(v, 0.0)
            gate_penalty = 1.6 if gate_states.get(v) is GateStatus.RESTRICTED else 1.0
            base_sec = e.distance_m / 1.4  # 1.4 m/s nominal pedestrian walking speed
            dynamic_sec = base_sec * gate_penalty * (1.0 + 2.5 * (rho ** 2))
            adj[u].append((v, dynamic_sec, base_sec))

    routes: list[EvacuationRoute] = []
    dyn_times: list[float] = []
    base_times: list[float] = []

    for node in nodes:
        if node.is_exit or not exits:
            continue
        best_cost: dict[str, float] = {node.node_id: 0.0}
        static_cost: dict[str, float] = {node.node_id: 0.0}
        parent: dict[str, str | None] = {node.node_id: None}
        pq: list[tuple[float, str]] = [(0.0, node.node_id)]

        while pq:
            cost, cur = heapq.heappop(pq)
            if cost > best_cost.get(cur, float("inf")):
                continue
            for nxt, d_sec, b_sec in adj.get(cur, []):
                nc = cost + d_sec
                if nc < best_cost.get(nxt, float("inf")):
                    best_cost[nxt] = nc
                    # True traversal delay when ignoring congestion
                    rho_nxt = density_map.get(nxt, 0.0)
                    static_cost[nxt] = static_cost[cur] + b_sec * (1.0 + 3.2 * (rho_nxt ** 2))
                    parent[nxt] = cur
                    heapq.heappush(pq, (nc, nxt))

        reachable = [ex for ex in exits if ex in best_cost]
        if not reachable:
            continue
        chosen_exit = min(reachable, key=lambda ex: best_cost[ex])
        path: list[str] = []
        curr: str | None = chosen_exit
        while curr is not None:
            path.append(curr)
            curr = parent[curr]
        path.reverse()

        est = round(best_cost[chosen_exit], 2)
        base = round(max(est, static_cost[chosen_exit]), 2)
        dyn_times.append(est)
        base_times.append(base)
        routes.append(
            EvacuationRoute(
                from_zone=node.node_id,
                target_exit=chosen_exit,
                waypoints=tuple(path),
                estimated_seconds=est,
                baseline_seconds=base,
            )
        )

    avg_dyn = round(sum(dyn_times) / max(1, len(dyn_times)), 2)
    avg_base = round(sum(base_times) / max(1, len(base_times)), 2)
    gain_pct = round(((avg_base - avg_dyn) / max(0.01, avg_base)) * 100.0, 2)
    return routes, avg_dyn, avg_base, max(0.0, gain_pct)