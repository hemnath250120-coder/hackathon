"""Response Planning Agent: assigns limited resources to ranked zones."""

from app.services.geo import distance_m
from app.services.routing import build_graph, shortest_route

SUPPLIES = {
    "boat": ["life jackets", "rescue ropes", "first aid kits", "drinking water"],
    "ground": ["first aid kits", "drinking water", "food packets", "stretcher"],
    "drone": ["spare batteries", "thermal camera if available"],
}


def recommend_supplies(zone: dict) -> list[str]:
    """List equipment and supplies for a zone, scaled by the people detected."""
    need = required_unit(zone)
    items = list(SUPPLIES[need])
    if zone["people"]:
        items.append(f"capacity for at least {zone['people']} detected people")
    return items


def required_unit(zone: dict) -> str:
    """Choose the type of team a zone needs."""
    if zone["people"] and zone["severity"] != "Low":
        return "boat"
    return "ground" if zone["people"] else "drone"


def plan(zones: list[dict], resources: list[dict], roads: list[dict]) -> list[dict]:
    """Greedily send the nearest available unit to each zone, by priority.

    Ground teams follow open roads. Boats and drones use straight lines.
    """
    graph = build_graph(roads)
    remaining = {r["name"]: int(r["units"]) for r in resources}
    assignments = []
    for zone in zones:
        need = required_unit(zone)
        target = (zone["lat"], zone["lon"])
        options = []
        for unit in resources:
            if unit["type"] != need or remaining[unit["name"]] < 1:
                continue
            start = (unit["lat"], unit["lon"])
            if need == "ground":
                found = shortest_route(graph, start, target)
            else:
                found = (distance_m(*start, *target), [start, target])
            if found:
                options.append((found[0], unit["name"], found[1]))
        if options:
            metres, name, path = min(options)
            remaining[name] -= 1
            how = "open-road route" if need == "ground" else "straight line"
            decision = f"Nearest available {need} unit, {metres:.0f} m ({how})."
        else:
            name, path = "Unassigned", []
            decision = f"No available or reachable {need} unit. Request support."
        assignments.append(
            {
                "rank": zone["rank"],
                "team": name,
                "decision": decision,
                "route": path,
                "supplies": recommend_supplies(zone),
            }
        )
    return assignments
