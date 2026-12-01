"""CSV and GeoJSON export of detection records."""

import csv
import io

from app.services.data import DETECTION_COLUMNS


def to_csv(records: list[dict]) -> str:
    """Serialise validated detections (known columns only) to CSV."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=DETECTION_COLUMNS, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(records)
    return buffer.getvalue()


def to_geojson(records: list[dict]) -> dict:
    """Serialise detections to a GeoJSON FeatureCollection."""
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [r["lon"], r["lat"]]},
                "properties": {k: r[k] for k in DETECTION_COLUMNS if k not in ("lat", "lon")},
            }
            for r in records
        ],
    }
