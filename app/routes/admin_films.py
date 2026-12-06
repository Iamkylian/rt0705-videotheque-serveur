"""Admin routes for films and supports."""

from __future__ import annotations

from flask import Blueprint, redirect, render_template, request, url_for

from app.api_errors import handle_api_error
from app.auth_helpers import admin_required
from app.csrf import ensure_csrf_token, validate_csrf_token
from app.forms_films import (
    NUMERIC_FORMATS,
    PHYSIC_FORMATS,
    film_fields_from_form,
    film_form_values,
    support_from_form,
)
from app.services.api_client import ApiError, delete_json, get_json, patch_json, post_json

admin_films_bp = Blueprint("admin_films", __name__)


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


@admin_films_bp.get("/admin/films/tmdb")
@admin_required
def tmdb_recherche():
    q = (request.args.get("q") or "").strip()
    annee_raw = (request.args.get("annee") or "").strip()
    erreurs: list[str] = []
    items: list = []

    if q:
        params: dict = {"q": q}
        if annee_raw:
            try:
                annee = int(annee_raw)
                if annee < 1888 or annee > 3000:
                    erreurs.append("L'année doit être entre 1888 et 3000.")
                else:
                    params["annee"] = annee
            except ValueError:
                erreurs.append("L'année doit être un entier.")
        if not erreurs:
            try:
                payload = get_json("/api/v1/tmdb/recherche", auth=True, params=params)
            except ApiError as exc:
                if exc.status_code in (401, 403, 503) or exc.status_code is None:
                    return handle_api_error(exc)
                erreurs = _format_api_details(exc)
            else:
                raw_items = payload.get("items") if isinstance(payload, dict) else None
                if not isinstance(raw_items, list):
                    return render_template(
                        "errors/503.html",
                        message="Réponse API inattendue",
                    ), 503
                items = raw_items

    return render_template(
        "admin/tmdb_recherche.html",
        q=q,
        annee=annee_raw,
        items=items,
        erreurs=erreurs,
        csrf_token=ensure_csrf_token(),
    )


@admin_films_bp.route("/admin/films/nouveau", methods=["GET", "POST"])
@admin_required
def nouveau():
    values = film_form_values()
    erreurs: list[str] = []

    if request.method == "GET":
        tmdb_raw = (request.args.get("tmdb_id") or "").strip()
        if tmdb_raw:
            try:
                tmdb_id = int(tmdb_raw)
            except ValueError:
                erreurs.append("Identifiant TMDB invalide.")
            else:
                try:
                    prefill = get_json(f"/api/v1/tmdb/films/{tmdb_id}", auth=True)
                except ApiError as exc:
                    if exc.status_code in (401, 403, 404, 503) or exc.status_code is None:
                        return handle_api_error(exc)
                    erreurs = _format_api_details(exc)
                else:
                    if not isinstance(prefill, dict):
                        return render_template(
                            "errors/503.html",
                            message="Réponse API inattendue",
                        ), 503
                    values = film_form_values(prefill)
                    values["support_type"] = "physique"
                    values["support_format"] = "DVD"
                    values["support_emplacement"] = ""

    if request.method == "POST":
        bad = _csrf_or_400()
        if bad:
            return bad

        values = {
            "titre": request.form.get("titre") or "",
            "annee": request.form.get("annee") or "",
            "realisateur": request.form.get("realisateur") or "",
            "genres": request.form.get("genres") or "",
            "duree_minutes": request.form.get("duree_minutes") or "",
            "synopsis": request.form.get("synopsis") or "",
            "affiche_url": request.form.get("affiche_url") or "",
            "backdrop_url": request.form.get("backdrop_url") or "",
            "bande_annonce_youtube": request.form.get("bande_annonce_youtube") or "",
            "tmdb_id": request.form.get("tmdb_id") or "",
            "support_type": request.form.get("support_type") or "physique",
            "support_format": request.form.get("support_format") or "",
            "support_emplacement": request.form.get("support_emplacement") or "",
        }
        film_payload, film_erreurs = film_fields_from_form(request.form)
        support, support_erreurs = support_from_form(
            {
                "type": values["support_type"],
                "format": values["support_format"],
                "emplacement": values["support_emplacement"],
            }
        )
        erreurs = film_erreurs + support_erreurs
        if not erreurs and support is not None:
            body = {**film_payload, "supports": [support]}
            try:
                created = post_json("/api/v1/films", body, auth=True, expected=(201,))
                film_id = created.get("id") if isinstance(created, dict) else None
                if not film_id:
                    erreurs.append("Réponse API inattendue.")
                else:
                    return redirect(url_for("films.detail", film_id=film_id), code=303)
            except ApiError as exc:
                if exc.status_code in (401, 403, 503) or exc.status_code is None:
                    return handle_api_error(exc)
                erreurs = _format_api_details(exc)

    return render_template(
        "admin/film_form.html",
        mode="create",
        values=values,
        erreurs=erreurs,
        physic_formats=PHYSIC_FORMATS,
        numeric_formats=NUMERIC_FORMATS,
        csrf_token=ensure_csrf_token(),
    )


@admin_films_bp.route("/admin/films/<film_id>/modifier", methods=["GET", "POST"])
@admin_required
def modifier(film_id: str):
    try:
        film = get_json(f"/api/v1/films/{film_id}", auth=True)
    except ApiError as exc:
        return handle_api_error(exc)
    if not isinstance(film, dict):
        return render_template("errors/503.html", message="Réponse API inattendue"), 503

    values = film_form_values(film)
    erreurs: list[str] = []

    if request.method == "POST":
        bad = _csrf_or_400()
        if bad:
            return bad
        values = {
            "titre": request.form.get("titre") or "",
            "annee": request.form.get("annee") or "",
            "realisateur": request.form.get("realisateur") or "",
            "genres": request.form.get("genres") or "",
            "duree_minutes": request.form.get("duree_minutes") or "",
            "synopsis": request.form.get("synopsis") or "",
            "affiche_url": request.form.get("affiche_url") or "",
            "backdrop_url": request.form.get("backdrop_url") or "",
            "bande_annonce_youtube": request.form.get("bande_annonce_youtube") or "",
            "tmdb_id": request.form.get("tmdb_id") or "",
        }
        payload, erreurs = film_fields_from_form(request.form)
        if not erreurs:
            try:
                patch_json(f"/api/v1/films/{film_id}", payload, auth=True)
                return redirect(url_for("films.detail", film_id=film_id), code=303)
            except ApiError as exc:
                if exc.status_code in (401, 403, 404, 503) or exc.status_code is None:
                    return handle_api_error(exc)
                erreurs = _format_api_details(exc)

    return render_template(
        "admin/film_form.html",
        mode="edit",
        film=film,
        values=values,
        erreurs=erreurs,
        physic_formats=PHYSIC_FORMATS,
        numeric_formats=NUMERIC_FORMATS,
        csrf_token=ensure_csrf_token(),
    )


@admin_films_bp.post("/admin/films/<film_id>/supprimer")
@admin_required
def supprimer(film_id: str):
    bad = _csrf_or_400()
    if bad:
        return bad
    try:
        delete_json(f"/api/v1/films/{film_id}", auth=True)
    except ApiError as exc:
        return handle_api_error(exc)
    return redirect(url_for("films.liste"), code=303)


def _render_film_detail(
    film_id: str,
    *,
    admin_erreurs: list[str] | None = None,
    open_support_panel: str | None = None,
):
    try:
        film = get_json(f"/api/v1/films/{film_id}", auth=True)
    except ApiError as exc:
        return handle_api_error(exc)
    if isinstance(film, dict):
        film_dict = film
    else:
        film_dict = {"id": film_id, "titre": film_id, "supports": []}
    return render_template(
        "films/detail.html",
        film=film_dict,
        mon_suivi=(film_dict.get("mon_suivi") or {"vu": False, "note": None}),
        erreurs=[],
        admin_erreurs=admin_erreurs or [],
        open_support_panel=open_support_panel or "",
        csrf_token=ensure_csrf_token(),
        physic_formats=PHYSIC_FORMATS,
        numeric_formats=NUMERIC_FORMATS,
    )


@admin_films_bp.post("/admin/films/<film_id>/supports")
@admin_required
def ajouter_support(film_id: str):
    bad = _csrf_or_400()
    if bad:
        return bad
    support, erreurs = support_from_form(request.form)
    if erreurs or support is None:
        return _render_film_detail(
            film_id,
            admin_erreurs=erreurs,
            open_support_panel="add",
        )

    try:
        post_json(f"/api/v1/films/{film_id}/supports", support, auth=True, expected=(201,))
    except ApiError as exc:
        return handle_api_error(exc)
    return redirect(url_for("films.detail", film_id=film_id), code=303)


@admin_films_bp.post("/admin/films/<film_id>/supports/<support_id>/modifier")
@admin_required
def modifier_support(film_id: str, support_id: str):
    bad = _csrf_or_400()
    if bad:
        return bad
    support, erreurs = support_from_form(request.form)
    if erreurs or support is None:
        return _render_film_detail(
            film_id,
            admin_erreurs=erreurs,
            open_support_panel=f"edit-{support_id}",
        )
    try:
        patch_json(
            f"/api/v1/films/{film_id}/supports/{support_id}",
            support,
            auth=True,
        )
    except ApiError as exc:
        return handle_api_error(exc)
    return redirect(url_for("films.detail", film_id=film_id), code=303)


@admin_films_bp.post("/admin/films/<film_id>/supports/<support_id>/supprimer")
@admin_required
def supprimer_support(film_id: str, support_id: str):
    bad = _csrf_or_400()
    if bad:
        return bad
    try:
        delete_json(f"/api/v1/films/{film_id}/supports/{support_id}", auth=True)
    except ApiError as exc:
        if exc.status_code == 409:
            return _render_film_detail(
                film_id,
                admin_erreurs=["Impossible de supprimer le dernier support."],
            )
        return handle_api_error(exc)
    return redirect(url_for("films.detail", film_id=film_id), code=303)
