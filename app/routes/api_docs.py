"""Admin-only Swagger UI (read-only). Spec is proxied through the frontend."""

from __future__ import annotations

from flask import Blueprint, Response, current_app, render_template, send_from_directory

from app.api_errors import handle_api_error
from app.auth_helpers import admin_required
from app.services.api_client import ApiError, get_text

api_docs_bp = Blueprint("api_docs", __name__)

_SWAGGER_ASSETS = frozenset({"swagger-ui-bundle.js", "swagger-ui.css"})


@api_docs_bp.get("/admin/api-docs")
@admin_required
def page():
    return render_template("admin/api_docs.html")


@api_docs_bp.get("/admin/api-docs/openapi.yaml")
@admin_required
def openapi_yaml():
    try:
        body = get_text("/api/v1/openapi.yaml")
    except ApiError as exc:
        return handle_api_error(exc)
    return Response(
        body,
        mimetype="application/yaml",
        headers={"Cache-Control": "no-store"},
    )


@api_docs_bp.get("/admin/api-docs/assets/<name>")
@admin_required
def asset(name: str):
    if name not in _SWAGGER_ASSETS:
        return ("", 404)
    return send_from_directory(current_app.config["SWAGGER_UI_DIR"], name)
