"""Flask application factory for the RT0705 presentation server."""

from __future__ import annotations

from flask import Flask, jsonify, render_template

from app.config import Config
from app.routes.demo import demo_bp
from app.services.api_client import ApiError, get_json


def create_app(config: type[Config] | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config or Config)
    app.register_blueprint(demo_bp)

    @app.get("/health")
    def health():
        api_status = "up"
        http_status = 200
        api_payload: dict | None = None

        try:
            api_payload = get_json("/health")
            if api_payload.get("status") != "ok":
                api_status = "degraded"
                http_status = 503
        except ApiError:
            api_status = "down"
            http_status = 503

        body = {
            "status": "ok" if http_status == 200 else "degraded",
            "service": "rt0705-videotheque-serveur",
            "api": api_status,
            "api_health": api_payload,
        }
        return jsonify(body), http_status

    @app.get("/")
    def index():
        api_status = "unknown"
        api_detail = None
        try:
            api_detail = get_json("/health")
            api_status = "up" if api_detail.get("status") == "ok" else "degraded"
        except ApiError as exc:
            api_status = "down"
            api_detail = {"error": str(exc)}

        return render_template(
            "index.html",
            api_base_url=app.config["API_BASE_URL"],
            api_status=api_status,
            api_detail=api_detail,
        )

    return app
