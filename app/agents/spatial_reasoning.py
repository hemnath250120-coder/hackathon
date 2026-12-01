"""Agent 3: Spatial Reasoning Agent."""

from __future__ import annotations

from collections import defaultdict

from app.agents.models import (
    AgentLogEntry,
    CandidateRoute,
    DamageZone,
    Facility,
    ResourceUnit,
    ZoneSpatialInfo,
)
from app.services.georef import dist_m
from app.services.routing import RoadGraph, RoadSegment, build_road_graph, find_route


class SpatialReasoningAgent:
    """Evaluates road blockages, facility proximity, and accessible response routes."""

    name = "Spatial Reasoning Agent"

    def run(
        self,
        zones: list[DamageZone],
        roads: list[RoadSegment],
        facilities: list[Facility],
        resources: list[ResourceUnit],
    ) -> tuple[dict[str, ZoneSpatialInfo], RoadGraph, AgentLogEntry]:
        """Compute road graph, nearest critical facility, and reachable resource paths."""
        graph = build_road_graph(roads)
        open_edges = sum(1 for r in roads if not r.blocked)
        blocked_edges = sum(1 for r in roads if r.blocked)

        spatial_map: dict[str, ZoneSpatialInfo] = {}
        unreachable_ground = 0

        for zone in zones:
            nearest_fac: str | None = None
            fac_dist: float | None = None
            if facilities:
                dists = [(dist_m(zone.lat, zone.lon, f.lat, f.lon), f.name) for f in facilities]
                fac_dist, nearest_fac = min(dists, key=lambda x: x[0])

            candidates: dict[str, list[CandidateRoute]] = defaultdict(list)
            for res in resources:
                if res.units <= 0:
                    continue
                if res.unit_type == "ground":
                    found = find_route(graph, (res.lat, res.lon), (zone.lat, zone.lon))
                    if found is None:
                        unreachable_ground += 1
                        continue
                    dist_val, path = found
                    method = "open road route"
                else:
                    dist_val = dist_m(res.lat, res.lon, zone.lat, zone.lon)
                    path = [(res.lat, res.lon), (zone.lat, zone.lon)]
                    method = "straight line"

                candidates[res.unit_type].append(
                    CandidateRoute(
                        resource_name=res.name,
                        unit_type=res.unit_type,
                        distance_m=round(dist_val, 1),
                        path=path,
                        method=method,
                    )
                )

            for unit_type in candidates:
                candidates[unit_type].sort(key=lambda c: c.distance_m)

            spatial_map[zone.zone_id] = ZoneSpatialInfo(
                zone_id=zone.zone_id,
                nearest_facility=nearest_fac,
                facility_dist_m=round(fac_dist, 1) if fac_dist is not None else None,
                candidates_by_type=dict(candidates),
            )

        log = AgentLogEntry(
            step=3,
            agent=self.name,
            input_summary=(
                f"{len(zones)} zones, {len(roads)} road segments "
                f"({open_edges} open, {blocked_edges} blocked), {len(facilities)} facilities"
            ),
            output_summary=f"Evaluated spatial access for {len(spatial_map)} zone(s)",
            reasoning=(
                "Built road graph excluding blocked segments; computed Dijkstra road paths for "
                "ground teams and straight-line paths for boats/drones, plus nearest facility "
                f"distances. Ground routes blocked/unavailable count: {unreachable_ground}."
            ),
        )
        return spatial_map, graph, log
