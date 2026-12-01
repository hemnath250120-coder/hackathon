"""Prioritisation Agent: transparent weighted scoring."""

WEIGHTS = {"people": 10.0, "vehicles": 2.0, "buildings": 3.0, "population": 0.05}


def prioritise(zones: list[dict]) -> list[dict]:
    """Score zones, rank them, and explain every score."""
    scored = []
    for zone in zones:
        base = sum(zone[name] * weight for name, weight in WEIGHTS.items())
        hazard = 1 + zone["water"] + zone["satellite_change"]
        reason = (
            f"{zone['people']} people, {zone['vehicles']} vehicles, "
            f"{zone['buildings']} buildings, {zone['population']} residents nearby; "
            f"water estimate {zone['water']:.0%}, satellite change "
            f"{zone['satellite_change']:.0%}. Score = {base:.1f} x {hazard:.2f}."
        )
        scored.append({**zone, "score": round(base * hazard, 1), "reason": reason})
    scored.sort(key=lambda z: z["score"], reverse=True)
    return [{**zone, "rank": rank} for rank, zone in enumerate(scored, start=1)]
