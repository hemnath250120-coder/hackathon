"""Agent 5: Response Planning Agent."""

from __future__ import annotations

from typing import Any

from app.agents.models import (
    AgentLogEntry,
    DeploymentAssignment,
    PrioritizedZone,
    ResourceUnit,
    ZoneSpatialInfo,
)


def _required_unit_type(action: str) -> str:
    if "boat" in action.lower():
        return "boat"
    if "ground" in action.lower():
        return "ground"
    return "drone"


class ResponsePlanningAgent:
    """Allocates available teams to ranked zones respecting unit counts and routes."""

    name = "Response Planning Agent"

    def run(
        self,
        ranked_zones: list[PrioritizedZone],
        spatial_map: dict[str, ZoneSpatialInfo],
        resources: list[ResourceUnit],
        simulated_data_used: bool,
    ) -> tuple[list[DeploymentAssignment], list[dict[str, Any]], str, AgentLogEntry]:
        """Assign nearest reachable units in priority order and produce route GeoJSON."""
        remaining = {r.name: r.units for r in resources}
        assignments: list[DeploymentAssignment] = []
        route_features: list[dict[str, Any]] = []
        assigned_count = 0

        for zone in ranked_zones:
            if zone.score <= 0:
                continue
            need = _required_unit_type(zone.action)
            spatial = spatial_map.get(zone.zone_id)
            candidates = spatial.candidates_by_type.get(need, []) if spatial else []

            chosen = next((c for c in candidates if remaining.get(c.resource_name, 0) > 0), None)
            if chosen is not None:
                remaining[chosen.resource_name] -= 1
                assigned_count += 1
                team = chosen.resource_name
                dist_val: float | None = chosen.distance_m
                decision = (
                    f"{chosen.resource_name} is nearest available {need} unit: "
                    f"{chosen.distance_m:.0f} m ({chosen.method})"
                )
                route_features.append(
                    {
                        "type": "Feature",
                        "properties": {
                            "team": chosen.resource_name,
                            "unit_type": need,
                            "zone_rank": zone.rank,
                            "zone_id": zone.zone_id,
                            "distance_m": chosen.distance_m,
                            "method": chosen.method,
                        },
                        "geometry": {
                            "type": "LineString",
                            "coordinates": [[lon, lat] for lat, lon in chosen.path],
                        },
                    }
                )
            else:
                team = "UNASSIGNED"
                dist_val = None
                decision = f"no available/reachable {need} unit"

            assignments.append(
                DeploymentAssignment(
                    priority=len(assignments) + 1,
                    zone_id=zone.zone_id,
                    lat=zone.lat,
                    lon=zone.lon,
                    score=zone.score,
                    action=zone.action,
                    team=team,
                    unit_type=need,
                    distance_m=dist_val,
                    evidence=zone.evidence,
                    decision=decision,
                )
            )

        sim_tag = " [INCLUDES SIMULATED DATA]" if simulated_data_used else ""
        sitrep = self._build_sitrep(assignments, sim_tag)
        log = AgentLogEntry(
            step=5,
            agent=self.name,
            input_summary=f"{len(ranked_zones)} ranked zones, {len(resources)} resource teams",
            output_summary=(
                f"{assigned_count} assigned, {len(assignments) - assigned_count} unassigned"
            ),
            reasoning=(
                "Allocated units greedily in descending priority rank while enforcing unit "
                "capacity limits and road-blockage constraints from Spatial Reasoning."
            ),
        )
        return assignments, route_features, sitrep, log

    @staticmethod
    def _build_sitrep(assignments: list[DeploymentAssignment], sim_tag: str) -> str:
        if not assignments:
            return f"No actionable priority zones with score > 0.{sim_tag}"
        top = assignments[0]
        assigned = sum(1 for a in assignments if a.team != "UNASSIGNED")
        return (
            f"Situation Summary{sim_tag}: {len(assignments)} priority zone(s) evaluated; "
            f"{assigned} resource assignment(s) dispatched. Highest priority is Zone "
            f"{top.zone_id} (score {top.score}, {top.action}) -> {top.team} ({top.decision})."
        )
