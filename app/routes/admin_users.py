"""Admin routes for user accounts."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.api_errors import handle_api_error
from app.auth_helpers import admin_required
from app.csrf import ensure_csrf_token, validate_csrf_token
from app.services.api_client import ApiError, get_json, patch_json, post_json

admin_users_bp = Blueprint("admin_users", __name__)


def _csrf_or_400():
    if not validate_csrf_token(request.form.get("csrf_token")):
        return render_template(
            "errors/generic.html",
            message="Jeton CSRF invalide. Rechargez la page.",
            status=400,
        ), 400
    return None


def _format_api_details(exc: ApiError) -> list[str]:
    """User-facing validation messages from API payload only (never str(exc))."""
    messages: list[str] = []
    error = exc.payload.get("error") if isinstance(exc.payload, dict) else None
    if isinstance(error, dict):
        if error.get("message"):
            messages.append(str(error["message"]))
        details = error.get("details")
        if isinstance(details, list):
            for item in details:
                if isinstance(item, dict):
                    field = item.get("field", "")
                    issue = item.get("issue", "")
                    messages.append(f"{field}: {issue}".strip(": "))
    if not messages:
        messages.append("La requête n'a pas pu être traitée.")
    return messages


@admin_users_bp.get("/admin/utilisateurs")
@admin_required
def liste():
    try:
        payload = get_json("/api/v1/admin/utilisateurs", auth=True)
    except ApiError as exc:
        return handle_api_error(exc)

    items = payload.get("items") if isinstance(payload, dict) else None
    if not isinstance(items, list):
        return render_template("errors/503.html", message="Réponse API inattendue"), 503

    return render_template(
        "admin/utilisateurs.html",
        utilisateurs=items,
        csrf_token=ensure_csrf_token(),
        erreurs=[],
        reset_user_id=None,
    )


@admin_users_bp.route("/admin/utilisateurs/nouveau", methods=["GET", "POST"])
@admin_required
def nouveau():
    valeurs = {"email": "", "nom_affiche": "", "mot_de_passe": ""}
    erreurs: list[str] = []

    if request.method == "POST":
        bad = _csrf_or_400()
        if bad:
            return bad

        email = (request.form.get("email") or "").strip()
        nom_affiche = (request.form.get("nom_affiche") or "").strip()
        mot_de_passe = request.form.get("mot_de_passe") or ""
        valeurs = {
            "email": email,
            "nom_affiche": nom_affiche,
            "mot_de_passe": "",
        }

        if not email or "@" not in email:
            erreurs.append("Email invalide.")
        if not nom_affiche:
            erreurs.append("Le nom affiché est obligatoire.")
        if len(mot_de_passe) < 12:
            erreurs.append("Le mot de passe doit contenir au moins 12 caractères.")

        if not erreurs:
            try:
                post_json(
                    "/api/v1/admin/utilisateurs",
                    {
                        "email": email,
                        "nom_affiche": nom_affiche,
                        "mot_de_passe": mot_de_passe,
                    },
                    auth=True,
                    expected=(201,),
                )
                return redirect(url_for("admin_users.liste"), code=303)
            except ApiError as exc:
                if exc.status_code in (401, 403, 503) or exc.status_code is None:
                    return handle_api_error(exc)
                if exc.status_code == 409:
                    erreurs = ["Un compte existe déjà avec cet e-mail."]
                else:
                    erreurs = _format_api_details(exc)

    return render_template(
        "admin/utilisateur_form.html",
        valeurs=valeurs,
        erreurs=erreurs,
        csrf_token=ensure_csrf_token(),
    )


@admin_users_bp.post("/admin/utilisateurs/<user_id>/modifier")
@admin_required
def modifier(user_id: str):
    bad = _csrf_or_400()
    if bad:
        return bad

    payload: dict = {}
    nom_affiche = (request.form.get("nom_affiche") or "").strip()
    if nom_affiche:
        payload["nom_affiche"] = nom_affiche

    actif_raw = request.form.get("actif")
    if actif_raw in {"true", "false"}:
        payload["actif"] = actif_raw == "true"

    if not payload:
        return redirect(url_for("admin_users.liste"))

    try:
        patch_json(f"/api/v1/admin/utilisateurs/{user_id}", payload, auth=True)
    except ApiError as exc:
        if exc.status_code == 403:
            try:
                data = get_json("/api/v1/admin/utilisateurs", auth=True)
            except ApiError as inner:
                return handle_api_error(inner)
            items = data.get("items") if isinstance(data, dict) else []
            return render_template(
                "admin/utilisateurs.html",
                utilisateurs=items if isinstance(items, list) else [],
                csrf_token=ensure_csrf_token(),
                erreurs=["Impossible de désactiver un compte administrateur."],
                reset_user_id=None,
            )
        return handle_api_error(exc)

    return redirect(url_for("admin_users.liste"), code=303)


@admin_users_bp.post("/admin/utilisateurs/<user_id>/mot-de-passe")
@admin_required
def reinitialiser_mot_de_passe(user_id: str):
    bad = _csrf_or_400()
    if bad:
        return bad

    nouveau = request.form.get("nouveau_mot_de_passe") or ""
    confirmation = request.form.get("confirmation") or ""
    erreurs: list[str] = []

    if len(nouveau) < 12:
        erreurs.append("Le nouveau mot de passe doit contenir au moins 12 caractères.")
    if nouveau != confirmation:
        erreurs.append("La confirmation ne correspond pas au nouveau mot de passe.")

    if not erreurs:
        try:
            post_json(
                f"/api/v1/admin/utilisateurs/{user_id}/mot-de-passe",
                {"nouveau_mot_de_passe": nouveau},
                auth=True,
                expected=(204,),
            )
        except ApiError as exc:
            if exc.status_code in (401, 403, 503) or exc.status_code is None:
                return handle_api_error(exc)
            if exc.status_code == 404:
                erreurs = ["Compte introuvable."]
            else:
                erreurs = _format_api_details(exc)
        else:
            flash("Mot de passe réinitialisé (sessions révoquées).", "ok")
            return redirect(url_for("admin_users.liste"), code=303)

    try:
        data = get_json("/api/v1/admin/utilisateurs", auth=True)
    except ApiError as exc:
        return handle_api_error(exc)
    items = data.get("items") if isinstance(data, dict) else []
    return (
        render_template(
            "admin/utilisateurs.html",
            utilisateurs=items if isinstance(items, list) else [],
            csrf_token=ensure_csrf_token(),
            erreurs=erreurs,
            reset_user_id=user_id,
        ),
        400,
    )
