"""Spatial Reasoning Agent: population and nearby facilities."""

from app.services.geo import distance_m

RADIUS_M = 150.0


def analyse(zones: list[dict], facilities: list[dict], population: list[dict]) -> list[dict]:
    """Add nearby population and the closest facility to each zone."""
    results = []
    for zone in zones:

        def gap(place: dict, z: dict = zone) -> float:
            return distance_m(z["lat"], z["lon"], place["lat"], place["lon"])

        nearest = min(facilities, key=gap, default=None)
        results.append(
            {
                **zone,
                "population": int(sum(p["population"] for p in population if gap(p) <= RADIUS_M)),
                "facility": nearest["name"] if nearest else "None",
                "facility_m": round(gap(nearest)) if nearest else None,
            }
        )
    return results
