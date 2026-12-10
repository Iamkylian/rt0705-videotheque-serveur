"""Browser authentication routes (session cookie; API bearer stays server-side)."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.auth_helpers import (
    begin_mfa_challenge,
    clear_mfa_challenge,
    get_mfa_token,
    is_authenticated,
    login_required,
    login_user,
    logout_user,
)
from app.csrf import ensure_csrf_token, validate_csrf_token
from app.services.api_client import ApiError, post_json

auth_bp = Blueprint("auth", __name__)


def _apply_login_payload(payload: dict) -> str | None:
    """Return None on success, or an error message for the user."""
    if payload.get("mfa_requis") is True:
        mfa_token = payload.get("mfa_jeton")
        if not isinstance(mfa_token, str) or not mfa_token:
            return "Réponse API inattendue."
        begin_mfa_challenge(mfa_token)
        return None

    token = payload.get("access_token")
    utilisateur = payload.get("utilisateur")
    if not isinstance(token, str) or not isinstance(utilisateur, dict):
        return "Réponse API inattendue."
    login_user(token, utilisateur)
    return None


@auth_bp.route("/connexion", methods=["GET", "POST"])
def connexion():
    if is_authenticated():
        return redirect(url_for("films.liste"))
    if get_mfa_token():
        return redirect(url_for("auth.totp"))

    erreurs: list[str] = []
    email = ""

    if request.method == "POST":
        if not validate_csrf_token(request.form.get("csrf_token")):
            erreurs.append("Jeton CSRF invalide. Rechargez la page.")
        else:
            email = (request.form.get("email") or "").strip()
            password = request.form.get("mot_de_passe") or ""
            if not email or not password:
                erreurs.append("L'adresse e-mail et le mot de passe sont obligatoires.")
            else:
                try:
                    payload = post_json(
                        "/api/v1/auth/login",
                        {"email": email, "mot_de_passe": password},
                        auth=False,
                        expected=(200,),
                    )
                    if not isinstance(payload, dict):
                        erreurs.append("Réponse API inattendue.")
                    else:
                        err = _apply_login_payload(payload)
                        if err:
                            erreurs.append(err)
                        elif get_mfa_token():
                            return redirect(url_for("auth.totp"), code=303)
                        else:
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


@auth_bp.route("/connexion/totp", methods=["GET", "POST"])
def totp():
    if is_authenticated():
        return redirect(url_for("films.liste"))

    mfa_token = get_mfa_token()
    if not mfa_token:
        return redirect(url_for("auth.connexion"))

    erreurs: list[str] = []

    if request.method == "POST":
        if not validate_csrf_token(request.form.get("csrf_token")):
            erreurs.append("Jeton CSRF invalide. Rechargez la page.")
        else:
            code = (request.form.get("code") or "").strip()
            if not code.isdigit() or len(code) != 6:
                erreurs.append("Le code TOTP doit contenir exactement 6 chiffres.")
            else:
                try:
                    payload = post_json(
                        "/api/v1/auth/totp",
                        {"mfa_jeton": mfa_token, "code": code},
                        auth=False,
                        expected=(200,),
                    )
                    if not isinstance(payload, dict):
                        erreurs.append("Réponse API inattendue.")
                    else:
                        clear_mfa_challenge()
                        err = _apply_login_payload(payload)
                        if err:
                            erreurs.append(err)
                        else:
                            return redirect(url_for("films.liste"), code=303)
                except ApiError as exc:
                    if exc.status_code in (401, 422):
                        erreurs.append("Code TOTP invalide.")
                    elif exc.status_code is None:
                        erreurs.append("API indisponible. Réessayez plus tard.")
                    else:
                        erreurs.append("Vérification TOTP impossible pour le moment.")

    return render_template(
        "auth/totp.html",
        erreurs=erreurs,
        csrf_token=ensure_csrf_token(),
    )


@auth_bp.post("/connexion/totp/annuler")
def totp_annuler():
    if not validate_csrf_token(request.form.get("csrf_token")):
        flash("Jeton CSRF invalide.", "error")
        return redirect(url_for("auth.connexion"))
    clear_mfa_challenge()
    return redirect(url_for("auth.connexion"), code=303)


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
