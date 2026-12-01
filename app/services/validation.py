"""Input validation and sanitisation for uploaded disaster CSV files."""

from __future__ import annotations

import csv
import io
import math
from dataclasses import dataclass

MAX_UPLOAD_BYTES = 2 * 1024 * 1024  # 2 MB
MAX_CSV_ROWS = 10_000
ALLOWED_CLASSES = {"person", "car", "truck", "bus", "boat", "building"}
REQUIRED_DETECTION_COLS = {"track_id", "class", "lat", "lon"}


class ValidationError(ValueError):
    """Raised when uploaded file or CSV payload fails security/schema checks."""


@dataclass(frozen=True)
class DetectionRecord:
    """Validated georeferenced detection record."""

    track_id: str
    obj_class: str
    lat: float
    lon: float
    water: float
    conf: float
    time_s: float
    x1: float = 0.0
    y1: float = 0.0
    x2: float = 0.0
    y2: float = 0.0
    simulated: bool = False


def _parse_finite_float(raw: str | None, field: str, row_num: int) -> float:
    if raw is None or raw.strip() == "":
        raise ValidationError(f"Row {row_num}: missing value for '{field}'.")
    try:
        val = float(raw)
    except ValueError as exc:
        raise ValidationError(f"Row {row_num}: invalid number for '{field}'.") from exc
    if not math.isfinite(val):
        raise ValidationError(f"Row {row_num}: non-finite number for '{field}'.")
    return val


def validate_coordinates(lat: float, lon: float, row_num: int) -> None:
    """Ensure latitude and longitude are within WGS-84 bounds."""
    if not (-90.0 <= lat <= 90.0):
        raise ValidationError(f"Row {row_num}: latitude {lat} out of [-90, 90] range.")
    if not (-180.0 <= lon <= 180.0):
        raise ValidationError(f"Row {row_num}: longitude {lon} out of [-180, 180] range.")


def parse_detections_csv(
    raw_bytes: bytes,
    filename: str | None = None,
    simulated: bool = False,
) -> list[DetectionRecord]:
    """Validate file size, CSV schema, row count, and coordinate ranges."""
    if filename is not None and not filename.lower().endswith(".csv"):
        raise ValidationError("Only .csv files are accepted.")
    if len(raw_bytes) == 0:
        raise ValidationError("Uploaded CSV file is empty.")
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise ValidationError("Uploaded file exceeds the 2 MB size limit.")

    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValidationError("CSV file must be valid UTF-8 text.") from exc

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValidationError("CSV file has no header row.")

    headers = {h.strip() for h in reader.fieldnames if h}
    missing = REQUIRED_DETECTION_COLS - headers
    if missing:
        cols = ", ".join(sorted(missing))
        raise ValidationError(f"CSV is missing required columns: {cols}.")

    records: list[DetectionRecord] = []
    for idx, row in enumerate(reader, start=2):
        if len(records) >= MAX_CSV_ROWS:
            raise ValidationError(f"CSV exceeds maximum allowed {MAX_CSV_ROWS} rows.")
        clean = {k.strip(): (v or "").strip() for k, v in row.items() if k}

        track_id = clean.get("track_id", "")
        if not track_id or len(track_id) > 64:
            raise ValidationError(f"Row {idx}: invalid or empty 'track_id'.")

        obj_class = clean.get("class", "").lower()
        if obj_class not in ALLOWED_CLASSES:
            allowed = ", ".join(sorted(ALLOWED_CLASSES))
            raise ValidationError(
                f"Row {idx}: unsupported class '{obj_class}'. Allowed: {allowed}."
            )

        lat = _parse_finite_float(clean.get("lat"), "lat", idx)
        lon = _parse_finite_float(clean.get("lon"), "lon", idx)
        validate_coordinates(lat, lon, idx)

        water = (
            _parse_finite_float(clean["water"], "water", idx)
            if clean.get("water")
            else 0.0
        )
        if not (0.0 <= water <= 1.0):
            raise ValidationError(f"Row {idx}: 'water' must be between 0.0 and 1.0.")

        conf = _parse_finite_float(clean["conf"], "conf", idx) if clean.get("conf") else 1.0
        if not (0.0 <= conf <= 1.0):
            raise ValidationError(f"Row {idx}: 'conf' must be between 0.0 and 1.0.")

        time_s = _parse_finite_float(clean["time_s"], "time_s", idx) if clean.get("time_s") else 0.0
        x1 = _parse_finite_float(clean["x1"], "x1", idx) if clean.get("x1") else 0.0
        y1 = _parse_finite_float(clean["y1"], "y1", idx) if clean.get("y1") else 0.0
        x2 = _parse_finite_float(clean["x2"], "x2", idx) if clean.get("x2") else 0.0
        y2 = _parse_finite_float(clean["y2"], "y2", idx) if clean.get("y2") else 0.0

        records.append(
            DetectionRecord(
                track_id=track_id,
                obj_class=obj_class,
                lat=lat,
                lon=lon,
                water=water,
                conf=conf,
                time_s=time_s,
                x1=x1,
                y1=y1,
                x2=x2,
                y2=y2,
                simulated=simulated,
            )
        )

    if not records:
        raise ValidationError("CSV file contains headers but zero data rows.")
    return records
