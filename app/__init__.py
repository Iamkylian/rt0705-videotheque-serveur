"""Flask application factory for the RT0705 presentation server."""

from __future__ import annotations

from pathlib import Path

from flask import Flask, jsonify, redirect, render_template, url_for
from flask_session import Session

from app.auth_helpers import admin_required, get_current_user, is_authenticated
from app.config import Config, short_version
from app.csrf import ensure_csrf_token
from app.routes.admin import admin_bp
from app.routes.admin_films import admin_films_bp
from app.routes.admin_users import admin_users_bp
from app.routes.api_docs import api_docs_bp
from app.routes.auth import auth_bp
from app.routes.demo import demo_bp
from app.routes.espace import espace_bp
from app.routes.films import films_bp
from app.routes.legal import legal_bp
from app.services.api_client import ApiError, get_json


def create_app(config: type[Config] | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config or Config)

    Path(app.config["SESSION_FILE_DIR"]).mkdir(parents=True, exist_ok=True)
    Session(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(films_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(admin_films_bp)
    app.register_blueprint(admin_users_bp)
    app.register_blueprint(api_docs_bp)
    app.register_blueprint(demo_bp)
    app.register_blueprint(legal_bp)
    app.register_blueprint(espace_bp)

    @app.context_processor
    def inject_globals():
        return {
            "current_user": get_current_user(),
            "is_authenticated": is_authenticated(),
            "csrf_token": ensure_csrf_token() if is_authenticated() else None,
            "app_version": short_version(app.config.get("GIT_SHA")),
        }

    @app.get("/health")
    def health():
        api_status = "up"
        http_status = 200
        api_payload: dict | None = None
        api_version = None

        try:
            api_payload = get_json("/health", auth=False)
            if not isinstance(api_payload, dict) or api_payload.get("status") != "ok":
                api_status = "degraded"
                http_status = 503
            if isinstance(api_payload, dict):
                raw = api_payload.get("version")
                if isinstance(raw, str) and raw.strip():
                    api_version = short_version(raw)
        except ApiError:
            api_status = "down"
            http_status = 503

        body = {
            "status": "ok" if http_status == 200 else "degraded",
            "service": "rt0705-videotheque-serveur",
            "version": short_version(app.config.get("GIT_SHA")),
            "api": api_status,
            "api_version": api_version,
            "api_health": api_payload,
        }
        return jsonify(body), http_status

    @app.get("/")
    def index():
        if is_authenticated():
            return redirect(url_for("films.liste"))
        return redirect(url_for("auth.connexion"))

    @app.get("/statut")
    @admin_required
    def statut():
        """Admin-only status page (no internal URLs or exception details)."""
        api_status = "unknown"
        api_detail: dict | str | None = None
        try:
            api_detail = get_json("/health", auth=False)
            healthy = isinstance(api_detail, dict) and api_detail.get("status") == "ok"
            api_status = "up" if healthy else "degraded"
        except ApiError as exc:
            app.logger.warning("Status page: API unreachable detail=%s", exc)
            api_status = "down"
            api_detail = {"status": "down"}

        return render_template(
            "index.html",
            api_status=api_status,
            api_detail=api_detail,
        )

    return app
