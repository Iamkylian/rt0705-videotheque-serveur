"""Session helpers for the presentation server."""

from __future__ import annotations

from functools import wraps
from typing import Any, Callable, TypeVar

from flask import redirect, render_template, session, url_for

F = TypeVar("F", bound=Callable[..., Any])


def get_current_user() -> dict[str, Any] | None:
    user = session.get("utilisateur")
    return user if isinstance(user, dict) else None


def is_authenticated() -> bool:
    return bool(session.get("access_token") and get_current_user())


def login_user(access_token: str, utilisateur: dict[str, Any]) -> None:
    session.clear()
    session["access_token"] = access_token
    session["utilisateur"] = {
        "id": utilisateur.get("id"),
        "email": utilisateur.get("email"),
        "nom_affiche": utilisateur.get("nom_affiche"),
        "role": utilisateur.get("role"),
        "actif": utilisateur.get("actif", True),
    }
    session.modified = True


def logout_user() -> None:
    session.clear()
    session.modified = True


def login_required(view: F) -> F:
    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any):
        if not is_authenticated():
            return redirect(url_for("auth.connexion"))
        return view(*args, **kwargs)

    return wrapped  # type: ignore[return-value]


def admin_required(view: F) -> F:
    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any):
        if not is_authenticated():
            return redirect(url_for("auth.connexion"))
        user = get_current_user() or {}
        if user.get("role") != "admin":
            return render_template("errors/403.html"), 403
        return view(*args, **kwargs)

    return wrapped  # type: ignore[return-value]
