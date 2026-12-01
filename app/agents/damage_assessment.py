"""Agent 2: Damage Assessment Agent."""

from __future__ import annotations

import math
from collections import Counter, defaultdict

from app.agents.models import AgentLogEntry, DamageZone, DedupedObject
from app.services.georef import EARTH_RADIUS_M, dist_m
from app.services.satellite import SatelliteChange


class DamageAssessmentAgent:
    """Clusters observations into 50 m spatial zones and fuses satellite change signals."""

    name = "Damage Assessment Agent"

    def run(
        self,
        objects: list[DedupedObject],
        sat_changes: list[SatelliteChange],
        cell_m: float = 50.0,
        sat_radius_m: float = 150.0,
    ) -> tuple[list[DamageZone], AgentLogEntry]:
        """Aggregate objects into grid cells and compute nearby satellite change intensity."""
        if not objects:
            log = AgentLogEntry(
                step=2,
                agent=self.name,
                input_summary="0 tracked objects",
                output_summary="0 damage zones",
                reasoning="No tracked objects available to form spatial damage zones.",
            )
            return [], log

        mean_lat = sum(o.lat for o in objects) / len(objects)
        dlat = math.degrees(cell_m / EARTH_RADIUS_M)
        dlon = dlat / max(math.cos(math.radians(mean_lat)), 1e-6)

        buckets: dict[str, list[DedupedObject]] = defaultdict(list)
        for obj in objects:
            zi = math.floor(obj.lat / dlat)
            zj = math.floor(obj.lon / dlon)
            buckets[f"{zi}_{zj}"].append(obj)

        zones: list[DamageZone] = []
        sat_hits = 0
        for zone_id, group in sorted(buckets.items()):
            counts = Counter(o.obj_class for o in group)
            people = counts.get("person", 0)
            vehicles = sum(counts.get(c, 0) for c in ("car", "truck", "bus", "boat"))
            buildings = counts.get("building", 0)
            water = sum(o.water for o in group) / len(group)
            lat = sum(o.lat for o in group) / len(group)
            lon = sum(o.lon for o in group) / len(group)

            near_sat = [
                s.changed for s in sat_changes if dist_m(lat, lon, s.lat, s.lon) < sat_radius_m
            ]
            sat_change = max(near_sat, default=0.0)
            if sat_change > 0.0:
                sat_hits += 1

            if (people > 0 and (water > 0.3 or sat_change > 0.3)) or sat_change > 0.5:
                severity = "High"
            elif people > 0 or vehicles > 0 or sat_change > 0.2:
                severity = "Medium"
            else:
                severity = "Low"

            zones.append(
                DamageZone(
                    zone_id=zone_id,
                    lat=lat,
                    lon=lon,
                    people=people,
                    vehicles=vehicles,
                    buildings=buildings,
                    water=round(water, 3),
                    sat_change=round(sat_change, 3),
                    severity=severity,
                )
            )

        log = AgentLogEntry(
            step=2,
            agent=self.name,
            input_summary=f"{len(objects)} tracked objects, {len(sat_changes)} satellite cells",
            output_summary=f"{len(zones)} grid zones ({sat_hits} matched nearby satellite change)",
            reasoning=(
                f"Clustered objects into {cell_m:.0f} m cells and fused maximum satellite pixel "
                f"change within {sat_radius_m:.0f} m to classify zone severity (High/Medium/Low)."
            ),
        )
        return zones, log
