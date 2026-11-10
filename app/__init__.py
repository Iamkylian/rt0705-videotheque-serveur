"""Flask application factory for the RT0705 presentation server."""

from __future__ import annotations

from pathlib import Path

from flask import Flask, jsonify, redirect, render_template, url_for
from flask_session import Session

from app.auth_helpers import get_current_user, is_authenticated
from app.config import Config
from app.csrf import ensure_csrf_token
from app.routes.admin_films import admin_films_bp
from app.routes.admin_users import admin_users_bp
from app.routes.auth import auth_bp
from app.routes.demo import demo_bp
from app.routes.films import films_bp
from app.services.api_client import ApiError, get_json


def create_app(config: type[Config] | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config or Config)

    Path(app.config["SESSION_FILE_DIR"]).mkdir(parents=True, exist_ok=True)
    Session(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(films_bp)
    app.register_blueprint(admin_films_bp)
    app.register_blueprint(admin_users_bp)
    app.register_blueprint(demo_bp)

    @app.context_processor
    def inject_globals():
        return {
            "current_user": get_current_user(),
            "is_authenticated": is_authenticated(),
            "csrf_token": ensure_csrf_token() if is_authenticated() else None,
        }

    @app.get("/health")
    def health():
        api_status = "up"
        http_status = 200
        api_payload: dict | None = None

        try:
            api_payload = get_json("/health", auth=False)
            if not isinstance(api_payload, dict) or api_payload.get("status") != "ok":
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
        if is_authenticated():
            return redirect(url_for("films.liste"))
        return redirect(url_for("auth.connexion"))

    @app.get("/statut")
    def statut():
        """Keep a bootstrap status page available for demos/debug."""
        api_status = "unknown"
        api_detail = None
        try:
            api_detail = get_json("/health", auth=False)
            api_status = "up" if isinstance(api_detail, dict) and api_detail.get("status") == "ok" else "degraded"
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
