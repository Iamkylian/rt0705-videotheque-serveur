"""Map API failures to frontend responses (session cleared on 401)."""

from __future__ import annotations

from flask import redirect, render_template, url_for

from app.auth_helpers import logout_user
from app.services.api_client import ApiError


def handle_api_error(exc: ApiError):
    if exc.status_code == 401:
        logout_user()
        return redirect(url_for("auth.connexion"))
    if exc.status_code == 403:
        return render_template("errors/403.html"), 403
    if exc.status_code == 404:
        return render_template("errors/404.html"), 404
    if exc.status_code in (None, 503) or (exc.status_code is not None and exc.status_code >= 500):
        return render_template("errors/503.html", message=str(exc)), 503
    return render_template("errors/generic.html", message=str(exc), status=exc.status_code or 400), (
        exc.status_code or 400
    )
