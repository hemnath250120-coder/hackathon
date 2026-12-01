"""Georeferencing and distance maths (standard library only)."""

import math

EARTH_RADIUS_M = 6378137.0


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Approximate ground distance between two nearby points, in metres."""
    east = math.radians(lon2 - lon1) * math.cos(math.radians((lat1 + lat2) / 2))
    return EARTH_RADIUS_M * math.hypot(east, math.radians(lat2 - lat1))


def georeference(
    u: float,
    v: float,
    width: int,
    height: int,
    hfov_deg: float,
    lat: float,
    lon: float,
    alt_m: float,
    yaw_deg: float,
    pitch_deg: float,
) -> tuple[float, float] | None:
    """Project an image pixel onto flat ground.

    Assumes zero camera roll and no lens distortion. ``yaw_deg`` is clockwise
    from north and ``pitch_deg`` is degrees below the horizon. Returns
    ``(lat, lon)``, or ``None`` when the ray is too close to the horizon.
    """
    focal = (width / 2) / math.tan(math.radians(hfov_deg) / 2)
    x, y = (u - width / 2) / focal, (v - height / 2) / focal
    yaw, pitch = math.radians(yaw_deg), math.radians(pitch_deg)
    forward = math.cos(pitch) - y * math.sin(pitch)
    up = -math.sin(pitch) - y * math.cos(pitch)
    if up >= -0.05:
        return None
    scale = alt_m / -up
    east = scale * (forward * math.sin(yaw) + x * math.cos(yaw))
    north = scale * (forward * math.cos(yaw) - x * math.sin(yaw))
    return (
        lat + math.degrees(north / EARTH_RADIUS_M),
        lon + math.degrees(east / (EARTH_RADIUS_M * math.cos(math.radians(lat)))),
    )
