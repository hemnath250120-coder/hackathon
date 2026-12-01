"""Geospatial math helpers reused from core.py (flat-ground, zero-roll model)."""

from __future__ import annotations

import math
from collections.abc import Sequence

EARTH_RADIUS_M = 6_378_137.0


def georef(
    u: float,
    v: float,
    w: int,
    h: int,
    hfov: float,
    lat: float,
    lon: float,
    alt: float,
    yaw: float,
    pitch: float,
) -> tuple[float, float] | None:
    """Project image pixel (u, v) onto flat ground (lat, lon).

    Assumptions: flat ground, zero camera roll, no lens distortion.
    alt: height above ground (m); yaw: clockwise from north (deg);
    pitch: degrees below horizon (90 = nadir).
    """
    if w <= 0 or h <= 0 or alt <= 0 or not (0.0 < hfov < 180.0):
        return None
    f = (w / 2.0) / math.tan(math.radians(hfov) / 2.0)
    y = math.radians(yaw)
    p = math.radians(pitch)

    fwd = (math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), -math.sin(p))
    right = (math.cos(y), -math.sin(y), 0.0)
    # Cross product fwd x right
    down = (
        fwd[1] * right[2] - fwd[2] * right[1],
        fwd[2] * right[0] - fwd[0] * right[2],
        fwd[0] * right[1] - fwd[1] * right[0],
    )

    dx = (u - w / 2.0) / f
    dy = (v - h / 2.0) / f
    ray_e = fwd[0] + right[0] * dx + down[0] * dy
    ray_n = fwd[1] + right[1] * dx + down[1] * dy
    ray_z = fwd[2] + right[2] * dx + down[2] * dy

    if ray_z >= -0.05:  # near or above horizon: unreliable projection
        return None

    scale = alt / -ray_z
    east = ray_e * scale
    north = ray_n * scale
    cos_lat = math.cos(math.radians(lat))
    if abs(cos_lat) < 1e-9:
        return None
    out_lat = lat + math.degrees(north / EARTH_RADIUS_M)
    out_lon = lon + math.degrees(east / (EARTH_RADIUS_M * cos_lat))
    return (out_lat, out_lon)


def dist_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Approximate planar-equirectangular surface distance in metres."""
    x = math.radians(lon2 - lon1) * math.cos(math.radians((lat1 + lat2) / 2.0))
    y = math.radians(lat2 - lat1)
    return EARTH_RADIUS_M * math.hypot(x, y)


def _interp_1d(x: float, xs: Sequence[float], ys: Sequence[float]) -> float:
    """Linear interpolation with clamping at endpoints."""
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            span = xs[i + 1] - xs[i]
            if span == 0:
                return ys[i]
            frac = (x - xs[i]) / span
            return ys[i] + frac * (ys[i + 1] - ys[i])
    return ys[-1]


def pose_at(telemetry: Sequence[dict[str, float]], t: float) -> dict[str, float]:
    """Interpolate UAV pose at timestamp t with yaw angle unwrapping."""
    if not telemetry:
        raise ValueError("Telemetry sequence must not be empty.")
    ordered = sorted(telemetry, key=lambda row: row["time_s"])
    times = [float(r["time_s"]) for r in ordered]

    out: dict[str, float] = {}
    for key in ("lat", "lon", "alt_m", "pitch_deg"):
        vals = [float(r[key]) for r in ordered]
        out[key] = _interp_1d(t, times, vals)

    # Unwrap yaw angles in radians to prevent 359 -> 1 deg wrap artefacts.
    yaws_rad = [math.radians(float(r["yaw_deg"])) for r in ordered]
    unwrapped = [yaws_rad[0]]
    for angle in yaws_rad[1:]:
        diff = angle - unwrapped[-1]
        while diff > math.pi:
            diff -= 2.0 * math.pi
        while diff < -math.pi:
            diff += 2.0 * math.pi
        unwrapped.append(unwrapped[-1] + diff)

    out["yaw_deg"] = math.degrees(_interp_1d(t, times, unwrapped)) % 360.0
    return out
