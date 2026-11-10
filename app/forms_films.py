"""Parse HTML film/support forms into API JSON payloads."""

from __future__ import annotations

from typing import Any


PHYSIC_FORMATS = ["DVD", "Blu-ray", "Blu-ray 4K", "VHS", "Autre"]
NUMERIC_FORMATS = ["MP4", "MKV", "AVI", "Autre"]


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

    if not titre:
        erreurs.append("Le titre est obligatoire.")

    annee: int | None = None
    if not annee_raw:
        erreurs.append("L'année est obligatoire.")
    else:
        try:
            annee = int(annee_raw)
        except ValueError:
            erreurs.append("L'année doit être un entier.")

    duree_minutes: int | None = None
    if duree_raw:
        try:
            duree_minutes = int(duree_raw)
        except ValueError:
            erreurs.append("La durée doit être un entier.")

    if affiche_url and not affiche_url.startswith("https://"):
        erreurs.append("L'URL d'affiche doit commencer par https://")

    payload: dict[str, Any] = {
        "titre": titre,
        "annee": annee if annee is not None else 0,
        "realisateur": realisateur,
        "genres": genres,
        "duree_minutes": duree_minutes,
        "synopsis": synopsis,
        "affiche_url": affiche_url,
    }
    return payload, erreurs


def support_from_form(form, prefix: str = "") -> tuple[dict[str, Any] | None, list[str]]:
    erreurs: list[str] = []
    support_type = (form.get(f"{prefix}type") or "").strip()
    fmt = (form.get(f"{prefix}format") or "").strip()
    emplacement = (form.get(f"{prefix}emplacement") or "").strip()

    if support_type not in {"physique", "numerique"}:
        erreurs.append("Type de support invalide.")
    if not fmt:
        erreurs.append("Format de support obligatoire.")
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
    }
