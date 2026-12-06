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
    session.permanent = True
    session["access_token"] = access_token
    session["utilisateur"] = {
        "id": utilisateur.get("id"),
        "email": utilisateur.get("email"),
        "nom_affiche": utilisateur.get("nom_affiche"),
        "role": utilisateur.get("role"),
        "actif": utilisateur.get("actif", True),
        "totp_actif": bool(utilisateur.get("totp_actif", False)),
    }
    session.modified = True


def begin_mfa_challenge(mfa_jeton: str) -> None:
    """Store short-lived MFA token without granting an access session."""
    csrf = session.get("csrf_token")
    session.clear()
    session.permanent = True
    session["mfa_jeton"] = mfa_jeton
    if isinstance(csrf, str) and csrf:
        session["csrf_token"] = csrf
    session.modified = True


def clear_mfa_challenge() -> None:
    session.pop("mfa_jeton", None)
    session.modified = True


def get_mfa_jeton() -> str | None:
    token = session.get("mfa_jeton")
    return token if isinstance(token, str) and token else None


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
