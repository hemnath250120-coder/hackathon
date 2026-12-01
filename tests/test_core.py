"""Unit tests for georeferencing, routing, agents and the video helpers."""

import pytest

from app.agents.orchestrator import run_pipeline
from app.agents.planning import plan
from app.services.data import SAMPLE_DIR, InputError, load_context, parse_detections
from app.services.geo import distance_m, georeference
from app.services.routing import build_graph, shortest_route
from edge.pipeline import mean_error_m, pose_at

SAMPLE = (SAMPLE_DIR / "detections.csv").read_text(encoding="utf-8")


def project(yaw: float, pitch: float, u: float = 960):
    return georeference(u, 540, 1920, 1080, 78, 13.0, 80.0, 100, yaw, pitch)


@pytest.mark.parametrize("yaw", [0, 90, 180, 270])
def test_centre_pixel_at_45_degrees_lands_one_altitude_away(yaw):
    assert distance_m(13.0, 80.0, *project(yaw, 45)) == pytest.approx(100, abs=0.1)


def test_heading_direction_and_image_right():
    assert project(0, 45)[0] > 13.0
    assert project(90, 45)[1] > 80.0
    assert project(0, 90, u=1500)[1] > 80.0


def test_horizon_is_rejected():
    assert project(0, 0) is None


ROADS = [
    {"lat1": 13.0, "lon1": 80.0, "lat2": 13.0, "lon2": 80.001, "blocked": 1},
    {"lat1": 13.0, "lon1": 80.0, "lat2": 13.001, "lon2": 80.0, "blocked": 0},
    {"lat1": 13.001, "lon1": 80.0, "lat2": 13.0, "lon2": 80.001, "blocked": 0},
]


def test_route_avoids_blocked_road():
    _, path = shortest_route(build_graph(ROADS), (13.0, 80.0), (13.0, 80.001))
    assert (13.001, 80.0) in path


def test_unreachable_routes():
    assert shortest_route({}, (13, 80), (13, 80)) is None
    assert shortest_route(build_graph(ROADS[:1]), (13.0, 80.0), (13.0, 80.001)) is None
    assert shortest_route(build_graph(ROADS), (0, 0), (13.0, 80.0)) is None


def test_resource_limit_is_respected():
    zone = {"lat": 13.0, "lon": 80.0, "people": 1, "severity": "High"}
    zones = [{**zone, "rank": 1}, {**zone, "rank": 2}]
    boat = {"name": "B", "type": "boat", "lat": 13.0, "lon": 80.0, "units": 1}
    assert [a["team"] for a in plan(zones, [boat], [])] == ["B", "Unassigned"]


def test_pipeline_ranks_and_logs():
    result = run_pipeline(parse_detections(SAMPLE), load_context())
    scores = [z["score"] for z in result["zones"]]
    assert scores == sorted(scores, reverse=True)
    assert len(result["log"]) == 5


@pytest.mark.parametrize(
    "old,new",
    [
        ("13.08316", "999"),
        ("13.08316", "nan"),
        ("13.08316", "abc"),
        ("person", "alien"),
    ],
)
def test_bad_values_rejected(old, new):
    with pytest.raises(InputError):
        parse_detections(SAMPLE.replace(old, new, 1))


def test_empty_and_oversized_input_rejected():
    header, row = SAMPLE.splitlines()[:2]
    for text in ("", header, "\n".join([header] + [row] * 5001)):
        with pytest.raises(InputError):
            parse_detections(text)


def test_pose_interpolation_wraps_yaw():
    base = {"lat": 0, "lon": 0, "alt_m": 10, "pitch_deg": 45}
    rows = [{**base, "time_s": 0, "yaw_deg": 350}, {**base, "time_s": 2, "yaw_deg": 10}]
    assert pose_at(rows, 1)["yaw_deg"] == pytest.approx(0)
    assert pose_at(rows, 9)["yaw_deg"] == pytest.approx(10)


def test_mean_error():
    records = [{"track_id": 1, "lat": 13.0, "lon": 80.0}]
    assert mean_error_m(records, [{"track_id": 1, "lat": 13.0, "lon": 80.0}]) == 0
    assert mean_error_m(records, []) is None
