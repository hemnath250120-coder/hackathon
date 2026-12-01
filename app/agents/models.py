"""Shared data models for the 5-agent disaster assessment orchestrator."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class AgentLogEntry:
    """Structured reasoning record emitted by each agent."""

    step: int
    agent: str
    input_summary: str
    output_summary: str
    reasoning: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class DedupedObject:
    """Track-level deduplicated detection from Image Interpretation Agent."""

    track_id: str
    obj_class: str
    lat: float
    lon: float
    water: float
    conf: float
    frames: int
    simulated: bool = False


@dataclass(frozen=True)
class DamageZone:
    """Spatial 50 m zone aggregated by Damage Assessment Agent."""

    zone_id: str
    lat: float
    lon: float
    people: int
    vehicles: int
    buildings: int
    water: float
    sat_change: float
    severity: str


@dataclass(frozen=True)
class Facility:
    """Critical facility point (e.g., hospital, shelter)."""

    name: str
    lat: float
    lon: float
    simulated: bool = False


@dataclass(frozen=True)
class ResourceUnit:
    """Available emergency response team or asset."""

    name: str
    unit_type: str
    lat: float
    lon: float
    units: int
    simulated: bool = False


@dataclass(frozen=True)
class PopulationCell:
    """Estimated population density cell."""

    label: str
    lat: float
    lon: float
    population: int
    simulated: bool = False


@dataclass(frozen=True)
class CandidateRoute:
    """Pre-evaluated reachability from a resource unit to a zone."""

    resource_name: str
    unit_type: str
    distance_m: float
    path: list[tuple[float, float]]
    method: str


@dataclass(frozen=True)
class ZoneSpatialInfo:
    """Spatial context computed by Spatial Reasoning Agent for one zone."""

    zone_id: str
    nearest_facility: str | None
    facility_dist_m: float | None
    candidates_by_type: dict[str, list[CandidateRoute]]


@dataclass(frozen=True)
class PrioritizedZone:
    """Ranked zone output from Prioritisation Agent."""

    rank: int
    zone_id: str
    lat: float
    lon: float
    score: float
    severity: str
    action: str
    people: int
    vehicles: int
    buildings: int
    water: float
    sat_change: float
    population_est: int
    nearest_facility: str | None
    facility_dist_m: float | None
    evidence: str


@dataclass(frozen=True)
class DeploymentAssignment:
    """Final resource assignment from Response Planning Agent."""

    priority: int
    zone_id: str
    lat: float
    lon: float
    score: float
    action: str
    team: str
    unit_type: str
    distance_m: float | None
    evidence: str
    decision: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
