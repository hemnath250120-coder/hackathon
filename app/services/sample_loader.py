"""Load sample/ CSV datasets (explicitly marked SIMULATED)."""

from __future__ import annotations

import csv
from pathlib import Path

from app.agents.models import Facility, PopulationCell, ResourceUnit
from app.services.routing import RoadSegment
from app.services.satellite import SatelliteChange
from app.services.validation import DetectionRecord, parse_detections_csv

SAMPLE_DIR = Path(__file__).resolve().parents[2] / "sample"


def load_sample_roads(path: Path | None = None) -> list[RoadSegment]:
    target = path or (SAMPLE_DIR / "roads.csv")
    with target.open("r", encoding="utf-8") as fh:
        return [
            RoadSegment(
                lat1=float(r["lat1"]),
                lon1=float(r["lon1"]),
                lat2=float(r["lat2"]),
                lon2=float(r["lon2"]),
                blocked=bool(int(r["blocked"])),
            )
            for r in csv.DictReader(fh)
        ]


def load_sample_resources(path: Path | None = None) -> list[ResourceUnit]:
    target = path or (SAMPLE_DIR / "resources.csv")
    with target.open("r", encoding="utf-8") as fh:
        return [
            ResourceUnit(
                name=r["name"].strip(),
                unit_type=r["type"].strip().lower(),
                lat=float(r["lat"]),
                lon=float(r["lon"]),
                units=int(r["units"]),
                simulated=True,
            )
            for r in csv.DictReader(fh)
        ]


def load_sample_facilities(path: Path | None = None) -> list[Facility]:
    target = path or (SAMPLE_DIR / "facilities.csv")
    if not target.exists():
        return []
    with target.open("r", encoding="utf-8") as fh:
        return [
            Facility(
                name=r["name"].strip(),
                lat=float(r["lat"]),
                lon=float(r["lon"]),
                simulated=True,
            )
            for r in csv.DictReader(fh)
        ]


def load_sample_population(path: Path | None = None) -> list[PopulationCell]:
    target = path or (SAMPLE_DIR / "population.csv")
    if not target.exists():
        return []
    with target.open("r", encoding="utf-8") as fh:
        return [
            PopulationCell(
                label=r["zone_label"].strip(),
                lat=float(r["lat"]),
                lon=float(r["lon"]),
                population=int(r["population"]),
                simulated=True,
            )
            for r in csv.DictReader(fh)
        ]


def load_sample_satellite(path: Path | None = None) -> list[SatelliteChange]:
    target = path or (SAMPLE_DIR / "satellite_changes.csv")
    if not target.exists():
        return []
    with target.open("r", encoding="utf-8") as fh:
        return [
            SatelliteChange(
                lat=float(r["lat"]),
                lon=float(r["lon"]),
                changed=float(r["changed"]),
                simulated=True,
            )
            for r in csv.DictReader(fh)
        ]


def load_sample_detections(path: Path | None = None) -> list[DetectionRecord]:
    target = path or (SAMPLE_DIR / "detections_sim.csv")
    return parse_detections_csv(target.read_bytes(), filename=target.name, simulated=True)
