"""Loading and validation of CSV inputs."""

import csv
import io
import math
from pathlib import Path

SAMPLE_DIR = Path(__file__).resolve().parents[2] / "sample"
MAX_ROWS = 5000
CLASSES = {"person", "car", "truck", "bus", "boat", "building"}
NUMERIC_RANGES = {
    "time_s": (0, 1e7),
    "track_id": (0, 1e9),
    "conf": (0, 1),
    "x1": (0, 1e5),
    "y1": (0, 1e5),
    "x2": (0, 1e5),
    "y2": (0, 1e5),
    "lat": (-90, 90),
    "lon": (-180, 180),
    "water": (0, 1),
}
DETECTION_COLUMNS = ["class", *NUMERIC_RANGES]


class InputError(ValueError):
    """Raised when user-supplied data is invalid. The message is safe to show."""


def parse_detections(text: str) -> list[dict]:
    """Validate detection CSV text and return typed records."""
    reader = csv.DictReader(io.StringIO(text))
    try:
        missing = set(DETECTION_COLUMNS) - set(reader.fieldnames or [])
        if missing:
            raise InputError(f"Missing columns: {', '.join(sorted(missing))}")
        records = []
        for line, row in enumerate(reader, start=2):
            if len(records) >= MAX_ROWS:
                raise InputError(f"Too many rows (limit {MAX_ROWS}).")
            records.append(_parse_row(row, line))
    except csv.Error as error:
        raise InputError("The file is not valid CSV.") from error
    if not records:
        raise InputError("The file has no detection rows.")
    return records


def _parse_row(row: dict, line: int) -> dict:
    """Validate a single detection row."""
    if row["class"] not in CLASSES:
        raise InputError(f"Line {line}: unknown object class.")
    record: dict = {"class": row["class"]}
    for name, (low, high) in NUMERIC_RANGES.items():
        try:
            value = float(row[name])
        except (TypeError, ValueError) as error:
            raise InputError(f"Line {line}: '{name}' must be a number.") from error
        if not math.isfinite(value) or not low <= value <= high:
            raise InputError(f"Line {line}: '{name}' is out of range.")
        record[name] = value
    return record


def load_table(name: str, text_columns: tuple[str, ...] = ()) -> list[dict]:
    """Load a bundled sample CSV, converting non-text columns to float."""
    with open(SAMPLE_DIR / name, newline="", encoding="utf-8") as handle:
        return [
            {k: v if k in text_columns else float(v) for k, v in row.items()}
            for row in csv.DictReader(handle)
        ]


def load_context() -> dict:
    """Load the simulated geospatial context used by the agents."""
    return {
        "roads": load_table("roads.csv"),
        "resources": load_table("resources.csv", ("name", "type")),
        "facilities": load_table("facilities.csv", ("name",)),
        "population": load_table("population.csv"),
        "satellite": load_table("satellite_changes.csv"),
    }
