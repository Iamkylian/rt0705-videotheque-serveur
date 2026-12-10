"""Parse HTML film/support forms into API JSON payloads."""

from __future__ import annotations

from typing import Any

PHYSIC_FORMATS = ["DVD", "Blu-ray", "Blu-ray 4K", "VHS", "Autre"]
NUMERIC_FORMATS = ["MP4", "MKV", "AVI", "Autre"]
FORMATS_BY_TYPE = {
    "physique": PHYSIC_FORMATS,
    "numerique": NUMERIC_FORMATS,
}


def _empty_to_none(value: str) -> str | None:
    value = value.strip()
    return value if value else None


def parse_genres(raw: str) -> list[str]:
    parts = [p.strip() for p in raw.split(",")]
    return [p for p in parts if p]


def film_fields_from_form(form) -> tuple[dict[str, Any], list[str]]:
    erreurs: list[str] = []
    titre = (form.get("titre") or "").strip()
    annee_raw = (form.get("annee") or "").strip()
    realisateur = _empty_to_none(form.get("realisateur") or "")
    genres = parse_genres(form.get("genres") or "")
    duree_raw = (form.get("duree_minutes") or "").strip()
    synopsis = _empty_to_none(form.get("synopsis") or "")
    affiche_url = _empty_to_none(form.get("affiche_url") or "")
    backdrop_url = _empty_to_none(form.get("backdrop_url") or "")
    bande_annonce = _empty_to_none(form.get("bande_annonce_youtube") or "")
    tmdb_raw = (form.get("tmdb_id") or "").strip()

    if not titre:
        erreurs.append("Le titre est obligatoire.")

    annee: int | None = None
    if not annee_raw:
        erreurs.append("L'année est obligatoire.")
    else:
        try:
            annee = int(annee_raw)
            if annee < 1888 or annee > 2100:
                erreurs.append("L'année doit être entre 1888 et 2100.")
        except ValueError:
            erreurs.append("L'année doit être un entier.")

    duree_minutes: int | None = None
    if duree_raw:
        try:
            duree_minutes = int(duree_raw)
            if duree_minutes < 1 or duree_minutes > 600:
                erreurs.append("La durée doit être entre 1 et 600 minutes.")
        except ValueError:
            erreurs.append("La durée doit être un entier.")

    if affiche_url and not affiche_url.startswith("https://"):
        erreurs.append("L'URL d'affiche doit commencer par https://")
    if backdrop_url and not backdrop_url.startswith("https://"):
        erreurs.append("L'URL d'image de fond doit commencer par https://")

    tmdb_id: int | None = None
    if tmdb_raw:
        try:
            tmdb_id = int(tmdb_raw)
            if tmdb_id < 1:
                erreurs.append("L'identifiant TMDB doit être un entier positif.")
                tmdb_id = None
        except ValueError:
            erreurs.append("L'identifiant TMDB doit être un entier.")

    if bande_annonce and len(bande_annonce) != 11:
        erreurs.append("La clé YouTube doit faire 11 caractères.")

    payload: dict[str, Any] = {
        "titre": titre,
        "annee": annee if annee is not None else 0,
        "realisateur": realisateur,
        "genres": genres,
        "duree_minutes": duree_minutes,
        "synopsis": synopsis,
        "affiche_url": affiche_url,
        "backdrop_url": backdrop_url,
        "bande_annonce_youtube": bande_annonce,
        "tmdb_id": tmdb_id,
    }
    return payload, erreurs


def support_from_form(form, prefix: str = "") -> tuple[dict[str, Any] | None, list[str]]:
    erreurs: list[str] = []
    support_type = (form.get(f"{prefix}type") or "").strip()
    fmt = (form.get(f"{prefix}format") or "").strip()
    emplacement = (form.get(f"{prefix}emplacement") or "").strip()

    if support_type not in FORMATS_BY_TYPE:
        erreurs.append("Type de support invalide.")
    if not fmt:
        erreurs.append("Format de support obligatoire.")
    elif support_type in FORMATS_BY_TYPE and fmt not in FORMATS_BY_TYPE[support_type]:
        expected_formats = ", ".join(FORMATS_BY_TYPE[support_type])
        erreurs.append(
            f"Format « {fmt} » incompatible avec le type « {support_type} » "
            f"(attendu : {expected_formats})."
        )
    if not emplacement:
        erreurs.append("Emplacement de support obligatoire.")

    if erreurs:
        return None, erreurs
    return {
        "type": support_type,
        "format": fmt,
        "emplacement": emplacement,
    }, []


def film_form_values(film: dict[str, Any] | None = None) -> dict[str, Any]:
    if not film:
        return {
            "titre": "",
            "annee": "",
            "realisateur": "",
            "genres": "",
            "duree_minutes": "",
            "synopsis": "",
            "affiche_url": "",
            "backdrop_url": "",
            "bande_annonce_youtube": "",
            "tmdb_id": "",
            "support_type": "physique",
            "support_format": "DVD",
            "support_emplacement": "",
        }
    return {
        "titre": film.get("titre") or "",
        "annee": film.get("annee") or "",
        "realisateur": film.get("realisateur") or "",
        "genres": ", ".join(film.get("genres") or []),
        "duree_minutes": film.get("duree_minutes") or "",
        "synopsis": film.get("synopsis") or "",
        "affiche_url": film.get("affiche_url") or "",
        "backdrop_url": film.get("backdrop_url") or "",
        "bande_annonce_youtube": film.get("bande_annonce_youtube") or "",
        "tmdb_id": film.get("tmdb_id") or "",
    }
