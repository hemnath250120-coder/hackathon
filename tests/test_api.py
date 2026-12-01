"""Integration tests for the web API."""

import io

import pytest

from app.main import create_app
from app.services.data import SAMPLE_DIR


@pytest.fixture
def client():
    return create_app().test_client()


def upload(client, content: bytes, name: str = "d.csv"):
    return client.post("/api/analyze", data={"detections": (io.BytesIO(content), name)})


def test_page_and_security_headers(client):
    response = client.get("/")
    assert response.status_code == 200
    assert 'lang="en"' in response.text
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]


def test_health_and_sample(client):
    assert client.get("/health").json == {"status": "ok"}
    data = client.get("/api/sample").json
    assert data["zones"] and data["assignments"]
    assert data["exports"]["geojson"]["type"] == "FeatureCollection"


def test_valid_upload(client):
    assert upload(client, (SAMPLE_DIR / "detections.csv").read_bytes()).status_code == 200


@pytest.mark.parametrize(
    "content,name",
    [
        (b"a,b\n1,2\n", "d.csv"),
        (b"\xff\xfe\x00", "d.csv"),
        (b"x", "d.exe"),
    ],
)
def test_invalid_upload(client, content, name):
    response = upload(client, content, name)
    assert response.status_code == 400
    assert response.json["error"]


def test_missing_file_too_large_and_not_found(client):
    assert client.post("/api/analyze").status_code == 400
    assert upload(client, b"x" * (3 * 1024 * 1024)).status_code == 413
    assert client.get("/nope").status_code == 404


def test_sample_returns_records_and_supplies(client):
    data = client.get("/api/sample").json
    assert {"class", "time_s", "x1", "y2", "lat", "lon"} <= data["detections"][0].keys()
    assert all(a["supplies"] for a in data["assignments"])
