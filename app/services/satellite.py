"""Satellite before/after grid change logic reused from satellite.py."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class SatelliteChange:
    """Detected change intensity in a north-up grid cell."""

    lat: float
    lon: float
    changed: float
    simulated: bool = False


def compute_grid_changes(
    before_grid: Sequence[Sequence[float]],
    after_grid: Sequence[Sequence[float]],
    north: float,
    south: float,
    east: float,
    west: float,
    grid: int = 10,
    thr: float = 40.0,
    min_frac: float = 0.2,
    simulated: bool = False,
) -> list[SatelliteChange]:
    """Compute per-cell pixel-difference change fraction on aligned 2D grids."""
    if not before_grid or not after_grid or grid <= 0:
        return []
    h = min(len(before_grid), len(after_grid))
    w = min(len(before_grid[0]), len(after_grid[0]))
    if h == 0 or w == 0:
        return []

    diff_mask = [
        [abs(float(after_grid[r][c]) - float(before_grid[r][c])) > thr for c in range(w)]
        for r in range(h)
    ]

    changes: list[SatelliteChange] = []
    for i in range(grid):
        r0, r1 = (i * h) // grid, ((i + 1) * h) // grid
        if r1 <= r0:
            continue
        for j in range(grid):
            c0, c1 = (j * w) // grid, ((j + 1) * w) // grid
            if c1 <= c0:
                continue
            total = (r1 - r0) * (c1 - c0)
            hits = sum(1 for r in range(r0, r1) for c in range(c0, c1) if diff_mask[r][c])
            frac = hits / total
            if frac > min_frac:
                lat = north - (i + 0.5) / grid * (north - south)
                lon = west + (j + 0.5) / grid * (east - west)
                changes.append(
                    SatelliteChange(lat=lat, lon=lon, changed=round(frac, 2), simulated=simulated)
                )
    return changes
