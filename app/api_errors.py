"""Map API failures to frontend responses (session cleared on 401)."""

from __future__ import annotations

from flask import current_app, redirect, render_template, url_for

from app.auth_helpers import logout_user
from app.services.api_client import ApiError

_GENERIC_UNAVAILABLE = "Service momentanément indisponible"
_GENERIC_REQUEST = "La requête n'a pas pu être traitée."


def handle_api_error(exc: ApiError):
    current_app.logger.warning("API error status=%s detail=%s", exc.status_code, exc)

    if exc.status_code == 401:
        logout_user()
        return redirect(url_for("auth.connexion"))
    if exc.status_code == 403:
        return render_template("errors/403.html"), 403
    if exc.status_code == 404:
        return render_template("errors/404.html"), 404
    if exc.status_code in (None, 503) or (exc.status_code is not None and exc.status_code >= 500):
        return render_template("errors/503.html", message=_GENERIC_UNAVAILABLE), 503
    status = exc.status_code or 400
    return (
        render_template("errors/generic.html", message=_GENERIC_REQUEST, status=status),
        status,
    )
