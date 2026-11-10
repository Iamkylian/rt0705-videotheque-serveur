"""Browser authentication routes (session cookie; API bearer stays server-side)."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.auth_helpers import is_authenticated, login_required, login_user, logout_user
from app.csrf import ensure_csrf_token, validate_csrf_token
from app.services.api_client import ApiError, post_json

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/connexion", methods=["GET", "POST"])
def connexion():
    if is_authenticated():
        return redirect(url_for("films.liste"))

    erreurs: list[str] = []
    email = ""

    if request.method == "POST":
        if not validate_csrf_token(request.form.get("csrf_token")):
            erreurs.append("Jeton CSRF invalide. Rechargez la page.")
        else:
            email = (request.form.get("email") or "").strip()
            password = request.form.get("mot_de_passe") or ""
            if not email or not password:
                erreurs.append("Email et mot de passe sont obligatoires.")
            else:
                try:
                    payload = post_json(
                        "/api/v1/auth/login",
                        {"email": email, "mot_de_passe": password},
                        auth=False,
                        expected=(200,),
                    )
                    token = payload.get("access_token")
                    utilisateur = payload.get("utilisateur")
                    if not isinstance(token, str) or not isinstance(utilisateur, dict):
                        erreurs.append("Réponse API inattendue.")
                    else:
                        login_user(token, utilisateur)
                        return redirect(url_for("films.liste"), code=303)
                except ApiError as exc:
                    if exc.status_code in (401, 422):
                        erreurs.append("Identifiants invalides")
                    elif exc.status_code is None:
                        erreurs.append("API indisponible. Réessayez plus tard.")
                    else:
                        erreurs.append("Connexion impossible pour le moment.")

    return render_template(
        "auth/connexion.html",
        erreurs=erreurs,
        email=email,
        csrf_token=ensure_csrf_token(),
    )


@auth_bp.post("/deconnexion")
@login_required
def deconnexion():
    if not validate_csrf_token(request.form.get("csrf_token")):
        flash("Jeton CSRF invalide.", "error")
        return redirect(url_for("films.liste"))

    try:
        post_json("/api/v1/auth/logout", auth=True, expected=(204,))
    except ApiError:
        # Always clear local session even if API logout fails.
        pass
    logout_user()
    return redirect(url_for("auth.connexion"), code=303)
