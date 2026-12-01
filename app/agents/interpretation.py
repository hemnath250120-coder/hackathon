"""Image Interpretation Agent: turns detections into zones."""

import math
from statistics import mean, median

from app.services.geo import EARTH_RADIUS_M

CELL_M = 50.0
VEHICLES = {"car", "truck", "bus", "boat"}


def deduplicate(records: list[dict]) -> list[dict]:
    """Keep one median position per tracked object."""
    tracks: dict[tuple, list[dict]] = {}
    for record in records:
        tracks.setdefault((record["track_id"], record["class"]), []).append(record)
    return [
        {"class": key[1], **{f: median(r[f] for r in group) for f in ("lat", "lon", "water")}}
        for key, group in tracks.items()
    ]


def build_zones(records: list[dict]) -> list[dict]:
    """Group unique objects into roughly 50 m grid zones."""
    objects = deduplicate(records)
    lat_step = math.degrees(CELL_M / EARTH_RADIUS_M)
    lon_step = lat_step / max(math.cos(math.radians(mean(o["lat"] for o in objects))), 0.01)
    cells: dict[tuple, list[dict]] = {}
    for item in objects:
        cell = (math.floor(item["lat"] / lat_step), math.floor(item["lon"] / lon_step))
        cells.setdefault(cell, []).append(item)
    return [
        {
            "lat": mean(o["lat"] for o in group),
            "lon": mean(o["lon"] for o in group),
            "people": sum(o["class"] == "person" for o in group),
            "vehicles": sum(o["class"] in VEHICLES for o in group),
            "buildings": sum(o["class"] == "building" for o in group),
            "water": mean(o["water"] for o in group),
        }
        for _, group in sorted(cells.items())
    ]
