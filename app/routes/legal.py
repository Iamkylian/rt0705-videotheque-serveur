"""Public legal pages (mentions and privacy)."""

from __future__ import annotations

from flask import Blueprint, render_template

legal_bp = Blueprint("legal", __name__)


@legal_bp.get("/mentions-legales")
def mentions_legales():
    return render_template("legal/mentions.html")


@legal_bp.get("/confidentialite")
def confidentialite():
    return render_template("legal/confidentialite.html")
