"""Film catalogue routes: list, detail, personal tracking."""

from __future__ import annotations

from typing import Any

from flask import Blueprint, redirect, render_template, request, url_for

from app.api_errors import handle_api_error
from app.auth_helpers import login_required
from app.csrf import ensure_csrf_token, validate_csrf_token
from app.forms_films import NUMERIC_FORMATS, PHYSIC_FORMATS
from app.services.api_client import ApiError, get_json, patch_json

films_bp = Blueprint("films", __name__)

ALLOWED_SORTS = {
    "cree_le_desc",
    "titre_asc",
    "titre_desc",
    "annee_desc",
    "annee_asc",
}


def _genres_from_films(items: list[Any]) -> list[str]:
    """Collect unique genres from the current catalogue payload (no extra API call)."""
    found: set[str] = set()
    for film in items:
        if not isinstance(film, dict):
            continue
        genres = film.get("genres")
        if not isinstance(genres, list):
            continue
        for genre in genres:
            if isinstance(genre, str):
                label = genre.strip()
                if label:
                    found.add(label)
    return sorted(found, key=str.casefold)


def _list_params_from_request() -> dict[str, Any]:
    params: dict[str, Any] = {}
    q = (request.args.get("q") or "").strip()
    if q:
        params["q"] = q
    genre = (request.args.get("genre") or "").strip()
    if genre:
        params["genre"] = genre
    vu = (request.args.get("vu") or "").strip()
    if vu in {"true", "false"}:
        params["vu"] = vu
    sort = (request.args.get("sort") or "").strip()
    if sort in ALLOWED_SORTS:
        params["sort"] = sort
    page = (request.args.get("page") or "").strip()
    if page.isdigit() and int(page) >= 1:
        params["page"] = page
    limit = (request.args.get("limit") or "").strip()
    if limit.isdigit() and 1 <= int(limit) <= 100:
        params["limit"] = limit
    return params


@films_bp.get("/films")
@login_required
def liste():
    params = _list_params_from_request()
    if "page" not in params:
        params["page"] = "1"
    if "limit" not in params:
        params["limit"] = "20"
    if "sort" not in params:
        params["sort"] = "cree_le_desc"

    try:
        payload = get_json("/api/v1/films", auth=True, params=params)
    except ApiError as exc:
        return handle_api_error(exc)

    items = payload.get("items") if isinstance(payload, dict) else None
    pagination = payload.get("pagination") if isinstance(payload, dict) else None
    if not isinstance(items, list) or not isinstance(pagination, dict):
        return render_template("errors/503.html", message="Réponse API inattendue"), 503

    genres = _genres_from_films(items)
    active_genre = (params.get("genre") or "").strip()
    if active_genre and active_genre not in genres:
        genres = sorted([*genres, active_genre], key=str.casefold)

    return render_template(
        "films/liste.html",
        films=items,
        pagination=pagination,
        genres=genres,
        filters={
            "q": params.get("q", ""),
            "genre": params.get("genre", ""),
            "vu": params.get("vu", ""),
            "sort": params.get("sort", "cree_le_desc"),
            "limit": params.get("limit", "20"),
        },
        csrf_token=ensure_csrf_token(),
    )


@films_bp.get("/films/<film_id>")
@login_required
def detail(film_id: str):
    try:
        film = get_json(f"/api/v1/films/{film_id}", auth=True)
    except ApiError as exc:
        return handle_api_error(exc)

    if not isinstance(film, dict):
        return render_template("errors/503.html", message="Réponse API inattendue"), 503

    mon_suivi = film.get("mon_suivi") or {"vu": False, "note": None}
    return render_template(
        "films/detail.html",
        film=film,
        mon_suivi=mon_suivi,
        erreurs=[],
        admin_erreurs=[],
        open_support_panel="",
        csrf_token=ensure_csrf_token(),
        physic_formats=PHYSIC_FORMATS,
        numeric_formats=NUMERIC_FORMATS,
    )


@films_bp.post("/films/<film_id>/mon-suivi")
@login_required
def mon_suivi(film_id: str):
    if not validate_csrf_token(request.form.get("csrf_token")):
        return render_template(
            "errors/generic.html",
            message="Jeton CSRF invalide. Rechargez la page.",
            status=400,
        ), 400

    vu = request.form.get("vu") == "on"
    note_raw = (request.form.get("note") or "").strip()
    body: dict[str, Any]
    if not vu:
        body = {"vu": False}
    else:
        body = {"vu": True}
        if note_raw == "":
            body["note"] = None
        else:
            try:
                note = int(note_raw)
            except ValueError:
                note = None
            if note is None or note < 1 or note > 5:
                try:
                    film = get_json(f"/api/v1/films/{film_id}", auth=True)
                except ApiError as exc:
                    return handle_api_error(exc)
                return render_template(
                    "films/detail.html",
                    film=film if isinstance(film, dict) else {"id": film_id, "titre": film_id},
                    mon_suivi={"vu": True, "note": None},
                    erreurs=["La note doit être un entier entre 1 et 5, ou vide."],
                    admin_erreurs=[],
                    open_support_panel="",
                    csrf_token=ensure_csrf_token(),
                    physic_formats=PHYSIC_FORMATS,
                    numeric_formats=NUMERIC_FORMATS,
                )
            body["note"] = note

    try:
        patch_json(f"/api/v1/films/{film_id}/mon-suivi", body, auth=True)
    except ApiError as exc:
        if exc.status_code == 422:
            try:
                film = get_json(f"/api/v1/films/{film_id}", auth=True)
            except ApiError as inner:
                return handle_api_error(inner)
            api_message = None
            error = exc.payload.get("error") if isinstance(exc.payload, dict) else None
            if isinstance(error, dict) and error.get("message"):
                api_message = str(error["message"])
            return render_template(
                "films/detail.html",
                film=film if isinstance(film, dict) else {"id": film_id},
                mon_suivi={"vu": vu, "note": body.get("note")},
                erreurs=[api_message or "La requête n'a pas pu être traitée."],
                admin_erreurs=[],
                open_support_panel="",
                csrf_token=ensure_csrf_token(),
                physic_formats=PHYSIC_FORMATS,
                numeric_formats=NUMERIC_FORMATS,
            )
        return handle_api_error(exc)

    return redirect(url_for("films.detail", film_id=film_id), code=303)
