"""Flask application: web UI and analysis API."""

from flask import Flask, Response, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from app.agents.orchestrator import run_pipeline
from app.services.data import SAMPLE_DIR, InputError, load_context, parse_detections
from app.services.export import to_csv, to_geojson

MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_TABLE_ROWS = 100
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self' https://unpkg.com; "
        "style-src 'self' https://unpkg.com; "
        "img-src 'self' data: https://tile.openstreetmap.org; "
        "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Strict-Transport-Security": "max-age=31536000",
}


def create_app() -> Flask:
    """Application factory."""
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES
    context = load_context()

    def analyse(text: str) -> Response:
        records = parse_detections(text)
        result = run_pipeline(records, context)
        return jsonify(
            **result,
            detections=records[:MAX_TABLE_ROWS],
            roads=context["roads"],
            facilities=context["facilities"],
            exports={"csv": to_csv(records), "geojson": to_geojson(records)},
        )

    @app.get("/")
    def index() -> str:
        return render_template("index.html")

    @app.get("/health")
    def health() -> Response:
        return jsonify(status="ok")

    @app.get("/api/sample")
    def sample() -> Response:
        return analyse((SAMPLE_DIR / "detections.csv").read_text(encoding="utf-8"))

    @app.post("/api/analyze")
    def analyze() -> Response:
        upload = request.files.get("detections")
        if upload is None or not (upload.filename or "").lower().endswith(".csv"):
            raise InputError("Choose a .csv file.")
        try:
            text = upload.read().decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise InputError("The file must be UTF-8 text.") from error
        return analyse(text)

    @app.errorhandler(InputError)
    def invalid_input(error: InputError):
        return jsonify(error=str(error)), 400

    @app.errorhandler(HTTPException)
    def http_error(error: HTTPException):
        return jsonify(error=error.name), error.code

    @app.after_request
    def secure(response: Response) -> Response:
        response.headers.update(SECURITY_HEADERS)
        return response

    return app


app = create_app()
