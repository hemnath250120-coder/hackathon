"""Drone video -> annotated video and georeferenced detection CSV/GeoJSON.

Usage: python -m edge.pipeline --video v.mp4 --telemetry t.csv [--truth truth.csv]
Telemetry columns: time_s,lat,lon,alt_m,yaw_deg,pitch_deg (alt is above ground).
Truth columns: track_id,lat,lon
"""

import argparse
import bisect
import csv
import json
from pathlib import Path
from statistics import mean, median

from app.services.data import CLASSES
from app.services.export import to_csv, to_geojson
from app.services.geo import distance_m, georeference


def pose_at(telemetry: list[dict], time_s: float) -> dict:
    """Linearly interpolate the drone pose, handling yaw wrap-around."""
    index = bisect.bisect_left([row["time_s"] for row in telemetry], time_s)
    before = telemetry[max(index - 1, 0)]
    after = telemetry[min(index, len(telemetry) - 1)]
    span = after["time_s"] - before["time_s"]
    ratio = min(max((time_s - before["time_s"]) / span, 0), 1) if span else 0
    pose = {k: before[k] + ratio * (after[k] - before[k]) for k in before}
    turn = (after["yaw_deg"] - before["yaw_deg"] + 180) % 360 - 180
    pose["yaw_deg"] = (before["yaw_deg"] + ratio * turn) % 360
    return pose


def mean_error_m(records: list[dict], truth: list[dict]) -> float | None:
    """Mean positional error of tracked objects against ground-truth points."""
    errors = []
    for point in truth:
        track = [r for r in records if r["track_id"] == point["track_id"]]
        if track:
            lat = median(r["lat"] for r in track)
            lon = median(r["lon"] for r in track)
            errors.append(distance_m(lat, lon, point["lat"], point["lon"]))
    return mean(errors) if errors else None


def read_numbers(path: str) -> list[dict]:
    """Read an all-numeric CSV file."""
    with open(path, newline="", encoding="utf-8") as handle:
        return [{k: float(v) for k, v in row.items()} for row in csv.DictReader(handle)]


def process(args: argparse.Namespace) -> list[dict]:
    """Detect, track and georeference objects; write the annotated video."""
    import cv2
    from ultralytics import YOLO

    model = YOLO(args.model)
    telemetry = read_numbers(args.telemetry)
    capture = cv2.VideoCapture(args.video)
    fps = capture.get(cv2.CAP_PROP_FPS) or 30
    width, height = int(capture.get(3)), int(capture.get(4))
    writer = cv2.VideoWriter(
        "out/annotated.mp4", cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height)
    )
    records: list[dict] = []
    frame_number = 0
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        result = model.track(frame, persist=True, verbose=False)[0]
        pose = pose_at(telemetry, frame_number / fps)
        mask = cv2.inRange(cv2.cvtColor(frame, cv2.COLOR_BGR2HSV), (8, 40, 50), (30, 200, 220))
        for box in result.boxes if result.boxes.id is not None else []:
            name = model.names[int(box.cls)]
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            point = georeference(
                (x1 + x2) / 2,
                y2,
                width,
                height,
                args.hfov,
                pose["lat"],
                pose["lon"],
                pose["alt_m"],
                pose["yaw_deg"],
                pose["pitch_deg"],
            )
            if name in CLASSES and point:
                region = mask[max(0, 2 * y1 - y2) : 2 * y2 - y1, max(0, 2 * x1 - x2) : 2 * x2 - x1]
                records.append(
                    {
                        "class": name,
                        "time_s": round(frame_number / fps, 2),
                        "track_id": int(box.id),
                        "conf": round(float(box.conf), 3),
                        "x1": x1,
                        "y1": y1,
                        "x2": x2,
                        "y2": y2,
                        "lat": point[0],
                        "lon": point[1],
                        "water": round(float((region > 0).mean()), 3),
                    }
                )
        writer.write(result.plot())
        frame_number += 1
    writer.release()
    capture.release()
    return records


def main() -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", required=True)
    parser.add_argument("--telemetry", required=True)
    parser.add_argument("--hfov", type=float, default=78.0)
    parser.add_argument("--model", default="yolov8n.pt")
    parser.add_argument("--truth")
    args = parser.parse_args()
    Path("out").mkdir(exist_ok=True)
    records = process(args)
    Path("out/detections.csv").write_text(to_csv(records), encoding="utf-8")
    Path("out/detections.geojson").write_text(json.dumps(to_geojson(records)), encoding="utf-8")
    print(f"{len(records)} detections written to out/")
    if args.truth:
        print(f"Mean positional error (m): {mean_error_m(records, read_numbers(args.truth))}")


if __name__ == "__main__":
    main()
