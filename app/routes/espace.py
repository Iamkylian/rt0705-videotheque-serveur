"""Personal space: watched films, notes, stats, account management."""

from __future__ import annotations

import base64
import json

from flask import (
    Blueprint,
    Response,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.api_errors import handle_api_error
from app.auth_helpers import admin_required, get_current_user, login_required, logout_user
from app.csrf import ensure_csrf_token, validate_csrf_token
from app.services.api_client import ApiError, delete_json, get_json, post_json

espace_bp = Blueprint("espace", __name__)

ONGLETS = ("vus", "notes", "stats", "compte")


def _csrf_or_400():
    if not validate_csrf_token(request.form.get("csrf_token")):
        return render_template(
            "errors/generic.html",
            message="Jeton CSRF invalide. Rechargez la page.",
            status=400,
        ), 400
    return None


def _onglet_courant() -> str:
    value = (request.args.get("onglet") or "vus").strip()
    return value if value in ONGLETS else "vus"


@espace_bp.get("/espace")
@login_required
def index():
    onglet = _onglet_courant()
    erreurs: list[str] = []
    suivis: list = []
    stats = None

    if onglet in ("vus", "notes"):
        try:
            payload = get_json("/api/v1/moi/suivis", auth=True)
        except ApiError as exc:
            return handle_api_error(exc)
        items = payload.get("items") if isinstance(payload, dict) else None
        if not isinstance(items, list):
            return render_template("errors/503.html", message="Réponse API inattendue"), 503
        if onglet == "vus":
            suivis = [item for item in items if isinstance(item, dict) and item.get("vu")]
        else:
            suivis = [
                item
                for item in items
                if isinstance(item, dict) and item.get("note") is not None
            ]
    elif onglet == "stats":
        try:
            stats = get_json("/api/v1/moi/statistiques", auth=True)
        except ApiError as exc:
            return handle_api_error(exc)
        if not isinstance(stats, dict):
            return render_template("errors/503.html", message="Réponse API inattendue"), 503

    return render_template(
        "espace/index.html",
        onglet=onglet,
        suivis=suivis,
        stats=stats,
        erreurs=erreurs,
        current_user=get_current_user(),
        csrf_token=ensure_csrf_token(),
    )


@espace_bp.post("/espace/mot-de-passe")
@login_required
def changer_mot_de_passe():
    bad = _csrf_or_400()
    if bad:
        return bad

    ancien = request.form.get("ancien_mot_de_passe") or ""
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
                "/api/v1/moi/mot-de-passe",
                {
                    "ancien_mot_de_passe": ancien,
                    "nouveau_mot_de_passe": nouveau,
                },
                auth=True,
                expected=(204,),
            )
        except ApiError as exc:
            if exc.status_code == 401:
                erreurs.append("Ancien mot de passe incorrect.")
            elif exc.status_code in (403, 503) or exc.status_code is None:
                return handle_api_error(exc)
            elif exc.status_code == 422:
                error = exc.payload.get("error") if isinstance(exc.payload, dict) else None
                if isinstance(error, dict) and error.get("message"):
                    erreurs.append(str(error["message"]))
                else:
                    erreurs.append("Le mot de passe ne respecte pas les règles.")
            else:
                erreurs.append("Impossible de changer le mot de passe pour le moment.")
        else:
            flash("Mot de passe mis à jour.", "ok")
            return redirect(url_for("espace.index", onglet="compte"), code=303)

    return (
        render_template(
            "espace/index.html",
            onglet="compte",
            suivis=[],
            stats=None,
            erreurs=erreurs,
            current_user=get_current_user(),
            csrf_token=ensure_csrf_token(),
        ),
        400,
    )


@espace_bp.get("/espace/export")
@login_required
def export_rgpd():
    try:
        payload = get_json("/api/v1/moi/export", auth=True)
    except ApiError as exc:
        return handle_api_error(exc)
    if not isinstance(payload, dict):
        return render_template("errors/503.html", message="Réponse API inattendue"), 503

    body = json.dumps(payload, ensure_ascii=False, indent=2)
    return Response(
        body,
        mimetype="application/json",
        headers={
            "Content-Disposition": 'attachment; filename="rt0705-export-rgpd.json"',
        },
    )


@espace_bp.post("/espace/supprimer")
@login_required
def supprimer_compte():
    bad = _csrf_or_400()
    if bad:
        return bad

    confirmation = (request.form.get("confirmation") or "").strip()
    mot_de_passe = request.form.get("mot_de_passe") or ""
    erreurs: list[str] = []

    if confirmation != "SUPPRIMER":
        erreurs.append("Tapez SUPPRIMER pour confirmer la suppression du compte.")
    if not mot_de_passe:
        erreurs.append("Le mot de passe est obligatoire.")

    if not erreurs:
        try:
            delete_json(
                "/api/v1/moi",
                {"mot_de_passe": mot_de_passe},
                auth=True,
                expected=(204,),
            )
        except ApiError as exc:
            if exc.status_code == 401:
                erreurs.append("Mot de passe incorrect.")
            elif exc.status_code == 409:
                erreurs.append("Impossible de supprimer le dernier compte admin actif.")
            elif exc.status_code in (403, 503) or exc.status_code is None:
                return handle_api_error(exc)
            elif exc.status_code == 422:
                erreurs.append("La suppression a été refusée (données invalides).")
            else:
                erreurs.append("Suppression impossible pour le moment.")
        else:
            logout_user()
            flash("Votre compte a été supprimé.", "ok")
            return redirect(url_for("auth.connexion"), code=303)

    return (
        render_template(
            "espace/index.html",
            onglet="compte",
            suivis=[],
            stats=None,
            erreurs=erreurs,
            current_user=get_current_user(),
            csrf_token=ensure_csrf_token(),
        ),
        400,
    )


def _qr_data_uri(qr_svg: str) -> str | None:
    """Encode API SVG as a data URI so templates never need |safe."""
    text = (qr_svg or "").strip()
    lowered = text.lower()
    if "<svg" not in lowered:
        return None
    encoded = base64.b64encode(text.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


@espace_bp.route("/espace/totp", methods=["GET", "POST"])
@admin_required
def totp_enrolement():
    user = get_current_user() or {}
    erreurs: list[str] = []
    pending = session.get("totp_enroll")
    if not isinstance(pending, dict):
        pending = {}

    if request.method == "POST":
        bad = _csrf_or_400()
        if bad:
            return bad

        action = (request.form.get("action") or "").strip()
        if action == "demarrer":
            try:
                payload = post_json(
                    "/api/v1/moi/totp/enrolement",
                    auth=True,
                    expected=(200,),
                )
            except ApiError as exc:
                if exc.status_code in (401, 403, 503) or exc.status_code is None:
                    return handle_api_error(exc)
                erreurs.append("Impossible de démarrer l’enrôlement TOTP.")
            else:
                if not isinstance(payload, dict):
                    erreurs.append("Réponse API inattendue.")
                else:
                    uri = payload.get("uri")
                    qr_svg = payload.get("qr_svg")
                    if not isinstance(uri, str) or not isinstance(qr_svg, str):
                        erreurs.append("Réponse API inattendue.")
                    else:
                        qr_data_uri = _qr_data_uri(qr_svg)
                        if not qr_data_uri:
                            erreurs.append("QR code invalide reçu de l’API.")
                        else:
                            pending = {"uri": uri, "qr_data_uri": qr_data_uri}
                            session["totp_enroll"] = pending
                            session.modified = True

        elif action == "activer":
            code = (request.form.get("code") or "").strip()
            if not code.isdigit() or len(code) != 6:
                erreurs.append("Le code de confirmation doit contenir 6 chiffres.")
            elif not pending.get("qr_data_uri"):
                erreurs.append("Aucun enrôlement en cours. Relancez l’étape QR.")
                session.pop("totp_enroll", None)
            else:
                try:
                    post_json(
                        "/api/v1/moi/totp/activation",
                        {"code": code},
                        auth=True,
                        expected=(204,),
                    )
                except ApiError as exc:
                    if exc.status_code == 401:
                        erreurs.append("Code de confirmation invalide.")
                    elif exc.status_code == 409:
                        erreurs.append("Aucun enrôlement en cours. Relancez l’étape QR.")
                        session.pop("totp_enroll", None)
                        pending = {}
                    elif exc.status_code in (403, 503) or exc.status_code is None:
                        return handle_api_error(exc)
                    else:
                        erreurs.append("Activation TOTP impossible pour le moment.")
                else:
                    session.pop("totp_enroll", None)
                    if isinstance(user, dict):
                        user = dict(user)
                        user["totp_actif"] = True
                        session["utilisateur"] = user
                        session.modified = True
                    flash("Authentification TOTP activée.", "ok")
                    return redirect(url_for("espace.index", onglet="compte"), code=303)
        else:
            erreurs.append("Action inconnue.")

    raw_qr = pending.get("qr_data_uri")
    qr_data_uri = raw_qr if isinstance(raw_qr, str) else None
    raw_uri = pending.get("uri")
    otpauth_uri = raw_uri if isinstance(raw_uri, str) else None
    etape = "scan" if qr_data_uri else "intro"

    return render_template(
        "espace/totp.html",
        erreurs=erreurs,
        etape=etape,
        qr_data_uri=qr_data_uri,
        otpauth_uri=otpauth_uri,
        totp_actif=bool(user.get("totp_actif")),
        csrf_token=ensure_csrf_token(),
    )
