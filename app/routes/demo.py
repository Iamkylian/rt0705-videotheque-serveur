"""Pedagogical routes required by the RT0705 subject before the final UI."""

from __future__ import annotations

import json
from pathlib import Path

from flask import Blueprint, render_template, request

demo_bp = Blueprint("demo", __name__, url_prefix="/demo")

_FILMS_JSON = Path(__file__).resolve().parent.parent / "data" / "films_demo.json"


@demo_bp.get("/")
def index():
    """Index of the three pedagogical demo pages from the subject."""
    return render_template("demo/index.html")


@demo_bp.get("/page-simple")
def page_simple():
    """Subject check: simple HTML page rendered by Jinja2."""
    return render_template("demo/page_simple.html")


@demo_bp.route("/formulaire", methods=["GET", "POST"])
def formulaire():
    """Subject check: HTML form processed in Python/Jinja2."""
    if request.method == "POST":
        titre = (request.form.get("titre") or "").strip()
        annee_raw = (request.form.get("annee") or "").strip()
        erreurs: list[str] = []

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
            else:
                if annee < 1888 or annee > 2100:
                    erreurs.append("L'année semble invalide.")

        if erreurs:
            return render_template(
                "demo/formulaire.html",
                erreurs=erreurs,
                titre=titre,
                annee=annee_raw,
            )

        return render_template(
            "demo/formulaire_resultat.html",
            titre=titre,
            annee=annee,
        )

    return render_template("demo/formulaire.html", erreurs=[], titre="", annee="")


@demo_bp.get("/films-json")
def films_json():
    """Subject check: Jinja template reading JSON data."""
    with _FILMS_JSON.open(encoding="utf-8") as handle:
        films = json.load(handle)
    return render_template(
        "demo/films_json.html",
        films=films,
        source=_FILMS_JSON.name,
    )
