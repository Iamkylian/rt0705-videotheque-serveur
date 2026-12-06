"""Admin dashboard: aggregated stats, catalogue export."""

from __future__ import annotations

import json
from typing import Any

from flask import Blueprint, Response, render_template, url_for

from app.api_errors import handle_api_error
from app.auth_helpers import admin_required
from app.csrf import ensure_csrf_token
from app.services.api_client import ApiError, get_json

admin_bp = Blueprint("admin", __name__)


def _bar_rows(mapping: Any) -> list[dict[str, Any]]:
    """Build CSS bar-chart rows from an API map of label → count."""
    if not isinstance(mapping, dict):
        return []
    items: list[tuple[str, int]] = []
    for key, value in mapping.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            continue
        count = int(value)
        if count < 0:
            continue
        items.append((str(key), count))
    items.sort(key=lambda pair: (-pair[1], pair[0]))
    peak = max((count for _, count in items), default=0) or 1
    return [
        {
            "label": label,
            "count": count,
            "pct": round(100 * count / peak),
        }
        for label, count in items
    ]


@admin_bp.get("/admin")
@admin_required
def dashboard():
    try:
        stats = get_json("/api/v1/admin/statistiques", auth=True)
    except ApiError as exc:
        return handle_api_error(exc)
    if not isinstance(stats, dict):
        return render_template("errors/503.html", message="Réponse API inattendue"), 503

    comptes = stats.get("comptes") if isinstance(stats.get("comptes"), dict) else {}
    return render_template(
        "admin/dashboard.html",
        stats=stats,
        comptes=comptes,
        bars_genre=_bar_rows(stats.get("par_genre")),
        bars_support=_bar_rows(stats.get("par_type_support")),
        bars_decennie=_bar_rows(stats.get("par_decennie")),
        export_url=url_for("admin.export_films"),
        csrf_token=ensure_csrf_token(),
    )


@admin_bp.get("/admin/export/films")
@admin_required
def export_films():
    try:
        payload = get_json("/api/v1/admin/export/films", auth=True)
    except ApiError as exc:
        return handle_api_error(exc)
    if not isinstance(payload, list):
        return render_template("errors/503.html", message="Réponse API inattendue"), 503

    body = json.dumps(payload, ensure_ascii=False, indent=2)
    return Response(
        body,
        mimetype="application/json",
        headers={
            "Content-Disposition": 'attachment; filename="rt0705-catalogue-films.json"',
        },
    )
