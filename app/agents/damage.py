"""Damage Assessment Agent: combines water estimate and satellite change."""

from app.services.geo import distance_m

RADIUS_M = 75.0


def assess(zones: list[dict], satellite: list[dict]) -> list[dict]:
    """Add satellite change and a severity level to each zone."""
    results = []
    for zone in zones:
        change = max(
            (
                s["changed"]
                for s in satellite
                if distance_m(zone["lat"], zone["lon"], s["lat"], s["lon"]) <= RADIUS_M
            ),
            default=0.0,
        )
        worst = max(change, zone["water"])
        severity = "High" if worst >= 0.5 else "Medium" if worst >= 0.25 else "Low"
        results.append({**zone, "satellite_change": change, "severity": severity})
    return results
