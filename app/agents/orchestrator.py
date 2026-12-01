"""Runs the specialised agents in order and records a reasoning log."""

from app.agents import damage, interpretation, planning, prioritisation, spatial


def run_pipeline(records: list[dict], context: dict) -> dict:
    """Execute all five rule-based agents on validated detections."""
    log: list[dict] = []

    def note(agent: str, message: str) -> None:
        log.append({"agent": agent, "message": message})

    zones = interpretation.build_zones(records)
    note("Image Interpretation", f"{len(records)} detections grouped into {len(zones)} zones.")
    zones = damage.assess(zones, context["satellite"])
    high = sum(z["severity"] == "High" for z in zones)
    note("Damage Assessment", f"{high} zones rated High severity.")
    zones = spatial.analyse(zones, context["facilities"], context["population"])
    note("Spatial Reasoning", "Added nearby population and nearest facility to each zone.")
    zones = prioritisation.prioritise(zones)
    note("Prioritisation", f"Top zone score is {zones[0]['score']}.")
    assignments = planning.plan(zones, context["resources"], context["roads"])
    unmet = sum(a["team"] == "Unassigned" for a in assignments)
    note("Response Planning", f"{len(assignments) - unmet} zones assigned, {unmet} unassigned.")
    return {"zones": zones, "assignments": assignments, "log": log}
