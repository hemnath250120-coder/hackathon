# Agentic AI Disaster Assessment and Response

A web app and drone-video pipeline that turns georeferenced detections into an
explainable emergency response plan.

> All files in `sample/` are **simulated**.

## Architecture

    drone video + telemetry -> edge/pipeline.py (YOLO, georeferencing) -> detections CSV
    detections CSV -> web app -> Image Interpretation -> Damage Assessment
                   -> Spatial Reasoning -> Prioritisation -> Response Planning
                   -> map, tables, reasoning log, CSV/GeoJSON

The agents are deterministic, rule-based modules coordinated by an orchestrator.
No language model is used.

## Run

    pip install -r requirements-dev.txt
    flask --app app.main run
    pytest --cov=app --cov=edge
    ruff check .

## Tests

24+ unit and API tests cover georeferencing, routing with blocked roads, resource
limits, input validation, security headers and video helpers. They run in GitHub
Actions (`.github/workflows/tests.yml`).

## Deploy

    # Live demo: https://hackathon-sl2n.onrender.com (Docker on Render)
    # Cloud Run alternative:
    gcloud run deploy disaster-response --source . --region asia-south1 --allow-unauthenticated

## Requirement status

| Requirement | Status | Where |
|---|---|---|
| Combine drone, satellite, road, population, facility, resource data | Partial (simulated context) | `app/services/data.py` |
| Detect people, vehicles, buildings | Partial: pretrained YOLO, no building class by default; not run on the server | `edge/pipeline.py` |
| Damage assessment | Partial: colour heuristic and pixel differencing, no trained damage model | `edge/` |
| Georeferencing | Done under stated assumptions | `app/services/geo.py` |
| Road access and routes | Partial: blocked roads are input data | `app/services/routing.py` |
| Specialised agents | Done (rule-based) | `app/agents/` |
| Explainable team, equipment and supply recommendations | Done (rule-based) | `app/agents/planning.py` |
| Annotated video | Implemented, not verified on real footage | `edge/pipeline.py` |
| Map, CSV and GeoJSON | Done | `app/static/`, `app/services/export.py` |
| Edge optimisation on embedded GPU | Not done | |
| Georeferencing error of 10 m or less | Unverified: needs real ground-truth points (`--truth`) | `edge/pipeline.py` |

## Security and accessibility

Upload size, row, type and range validation; text-only DOM rendering; CSP and other
security headers; pinned map library with integrity hashes; non-root container.
Skip link, landmarks, labelled controls, visible focus, live status messages and
text tables for map content.

## Limitations

Flat ground, zero camera roll and no lens distortion correction. Boats and drones use
straight-line distance. Greedy assignment is not globally optimal. Decisions need
review by a human responder.
