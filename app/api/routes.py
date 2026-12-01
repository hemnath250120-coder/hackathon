"""FastAPI routes for disaster assessment and response planning."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from fastapi import APIRouter, File, HTTPException, Query, Response, UploadFile

from app.agents.orchestrator import DisasterOrchestrator
from app.services.export import rows_to_csv
from app.services.sample_loader import (
    load_sample_detections,
    load_sample_facilities,
    load_sample_population,
    load_sample_resources,
    load_sample_roads,
    load_sample_satellite,
)
from app.services.validation import (
    MAX_UPLOAD_BYTES,
    DetectionRecord,
    ValidationError,
    parse_detections_csv,
)

router = APIRouter(prefix="/api", tags=["assessment"])
_orchestrator = DisasterOrchestrator()


@lru_cache(maxsize=1)
def _cached_context() -> tuple[Any, ...]:
    """Load static sample spatial layers once per worker."""
    return (
        load_sample_roads(),
        load_sample_facilities(),
        load_sample_resources(),
        load_sample_population(),
        load_sample_satellite(),
    )


def _run_with_detections(
    detections: list[DetectionRecord], source_label: str
) -> dict[str, Any]:
    roads, facilities, resources, population, satellite = _cached_context()
    return _orchestrator.run(
        detections=detections,
        roads=roads,
        facilities=facilities,
        resources=resources,
        population=population,
        sat_changes=satellite,
        source_label=source_label,
    )


@lru_cache(maxsize=1)
def _cached_sample_result() -> dict[str, Any]:
    return _run_with_detections(load_sample_detections(), "SIMULATED sample scenario")


async def _read_validated_upload(upload: UploadFile) -> list[DetectionRecord]:
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await upload.read(65_536)
        if not chunk:
            break
        total += len(chunk)
        if total > MAX_UPLOAD_BYTES:
            raise ValidationError("Uploaded file exceeds the 2 MB size limit.")
        chunks.append(chunk)
    return parse_detections_csv(b"".join(chunks), filename=upload.filename, simulated=False)


@router.get("/sample")
def get_sample_assessment() -> dict[str, Any]:
    """Run the 5-agent pipeline on the SIMULATED sample dataset."""
    return _cached_sample_result()


@router.post("/analyze")
async def analyze_detections_csv(file: UploadFile = File(...)) -> dict[str, Any]:
    """Validate an uploaded detections CSV and execute the 5-agent orchestrator."""
    try:
        detections = await _read_validated_upload(file)
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _run_with_detections(detections, f"Uploaded CSV ({file.filename or 'detections.csv'})")


@router.get("/export")
def export_sample(fmt: str = Query("csv", pattern="^(csv|geojson)$")) -> Response:
    """Download SIMULATED sample deployment CSV or GeoJSON."""
    return _format_export(_cached_sample_result(), fmt)


@router.post("/export")
async def export_uploaded(
    fmt: str = Query("csv", pattern="^(csv|geojson)$"),
    file: UploadFile | None = File(default=None),
) -> Response:
    """Download CSV or GeoJSON for an uploaded CSV (or sample if omitted)."""
    if file is None:
        result = _cached_sample_result()
    else:
        try:
            detections = await _read_validated_upload(file)
        except ValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        result = _run_with_detections(
            detections, f"Uploaded CSV ({file.filename or 'detections.csv'})"
        )
    return _format_export(result, fmt)


def _format_export(result: dict[str, Any], fmt: str) -> Response:
    if fmt == "geojson":
        payload = json.dumps(result["geojson"], indent=2)
        return Response(
            content=payload,
            media_type="application/geo+json",
            headers={"Content-Disposition": 'attachment; filename="disaster_plan.geojson"'},
        )
    fields = [
        "priority",
        "zone_id",
        "lat",
        "lon",
        "score",
        "action",
        "team",
        "unit_type",
        "distance_m",
        "evidence",
        "decision",
    ]
    csv_text = rows_to_csv(result["deployments"], fields)
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="deployment_plan.csv"'},
    )
