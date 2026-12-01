"""Agent 1: Image Interpretation Agent."""

from __future__ import annotations

from collections import Counter, defaultdict
from statistics import median

from app.agents.models import AgentLogEntry, DedupedObject
from app.services.validation import DetectionRecord


class ImageInterpretationAgent:
    """Deduplicates frame-level detections into unique tracked observations."""

    name = "Image Interpretation Agent"

    def run(
        self, detections: list[DetectionRecord]
    ) -> tuple[list[DedupedObject], AgentLogEntry]:
        """Group detections by (track_id, class) using median coordinates and water score."""
        grouped: dict[tuple[str, str], list[DetectionRecord]] = defaultdict(list)
        for rec in detections:
            grouped[(rec.track_id, rec.obj_class)].append(rec)

        objects: list[DedupedObject] = []
        class_counts: Counter[str] = Counter()
        water_exposed = 0

        for (track_id, obj_class), group in sorted(grouped.items()):
            med_lat = float(median(r.lat for r in group))
            med_lon = float(median(r.lon for r in group))
            med_water = float(median(r.water for r in group))
            avg_conf = sum(r.conf for r in group) / len(group)
            is_sim = any(r.simulated for r in group)

            objects.append(
                DedupedObject(
                    track_id=track_id,
                    obj_class=obj_class,
                    lat=med_lat,
                    lon=med_lon,
                    water=round(med_water, 3),
                    conf=round(avg_conf, 3),
                    frames=len(group),
                    simulated=is_sim,
                )
            )
            class_counts[obj_class] += 1
            if med_water > 0.3:
                water_exposed += 1

        cls_summary = ", ".join(f"{k}={v}" for k, v in sorted(class_counts.items())) or "none"
        log = AgentLogEntry(
            step=1,
            agent=self.name,
            input_summary=f"{len(detections)} raw georeferenced detection rows",
            output_summary=f"{len(objects)} unique tracked objects ({cls_summary})",
            reasoning=(
                "Grouped detections by (track_id, class) using median lat/lon and median "
                f"water-pixel ratio to remove duplicate frame observations; {water_exposed} "
                "object(s) show water-like context (>30%)."
            ),
        )
        return objects, log
