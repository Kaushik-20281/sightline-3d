from __future__ import annotations

from sightline.domain.spatial import (
    AlertLevel,
    GateStatus,
    TrackedEntity,
    VenueNode,
    ZoneForecast,
)


def forecast_zone_congestion(
    entities: list[TrackedEntity],
    nodes: list[VenueNode],
    gate_states: dict[str, GateStatus],
    horizon_sec: float = 30.0,
) -> list[ZoneForecast]:
    """Predicts 30-second forward zone crowd density using Kalman velocity vectors."""
    current_counts: dict[str, int] = {n.node_id: 0 for n in nodes}
    predicted_counts: dict[str, int] = {n.node_id: 0 for n in nodes}

    for ent in entities:
        if ent.zone_id in current_counts:
            current_counts[ent.zone_id] += 1
        fut_x = ent.x + ent.vx * horizon_sec
        fut_z = ent.z + ent.vz * horizon_sec
        if nodes:
            target_node = min(nodes, key=lambda n: (n.x - fut_x) ** 2 + (n.z - fut_z) ** 2)
            predicted_counts[target_node.node_id] += 1

    forecasts: list[ZoneForecast] = []
    for node in nodes:
        cur = current_counts[node.node_id]
        pred = predicted_counts[node.node_id]
        cap = max(1, node.capacity)
        cur_ratio = round(cur / cap, 3)
        pred_ratio = round(pred / cap, 3)
        g_status = gate_states.get(node.node_id, GateStatus.OPEN)

        if g_status is GateStatus.LOCKED or max(cur_ratio, pred_ratio) >= 0.85:
            alert = AlertLevel.CRITICAL
        elif g_status is GateStatus.RESTRICTED or max(cur_ratio, pred_ratio) >= 0.60:
            alert = AlertLevel.ELEVATED
        else:
            alert = AlertLevel.NOMINAL

        forecasts.append(
            ZoneForecast(
                zone_id=node.node_id,
                label=node.label,
                current_count=cur,
                predicted_count_30s=pred,
                density_ratio=cur_ratio,
                predicted_density_ratio=pred_ratio,
                alert=alert,
                gate_status=g_status,
            )
        )
    return forecasts