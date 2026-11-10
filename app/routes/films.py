"""Film catalogue routes (Lot 1: authenticated stub; Lot 2: full UI)."""

from __future__ import annotations

from flask import Blueprint, render_template

from app.auth_helpers import login_required
from app.csrf import ensure_csrf_token

films_bp = Blueprint("films", __name__)


@films_bp.get("/films")
@login_required
def liste():
    """Temporary authenticated landing page until Lot 2 catalogue is wired."""
    return render_template(
        "films/liste.html",
        csrf_token=ensure_csrf_token(),
        placeholder=True,
        films=[],
    )
