"""P2-1: local fonts, theme toggle, legal links, TMDB attribution."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_no_google_fonts_in_base_template():
    base = (ROOT / "app" / "templates" / "base.html").read_text(encoding="utf-8")
    assert "fonts.googleapis.com" not in base
    assert "fonts.gstatic.com" not in base
    assert "theme.js" in base
    assert "theme-boot.js" in base
    assert "tmdb-logo-official.svg" in base
    assert 'alt="TMDB"' in base
    assert "not endorsed or certified by TMDB" in base
    assert not (ROOT / "app" / "static" / "img" / "tmdb-logo.svg").exists()
    assert (ROOT / "app" / "static" / "img" / "tmdb-logo-official.svg").is_file()


def test_local_woff2_fonts_are_present():
    fonts = ROOT / "app" / "static" / "fonts"
    assert (fonts / "ibm-plex-sans-latin-400-normal.woff2").is_file()
    assert (fonts / "ibm-plex-mono-latin-400-normal.woff2").is_file()
    assert (fonts / "OFL-IBM-Plex.txt").is_file()
    css = (ROOT / "app" / "static" / "css" / "style.css").read_text(encoding="utf-8")
    assert "../fonts/ibm-plex-sans-latin-400-normal.woff2" in css
    assert '[data-theme="light"]' in css
    assert '[data-theme="dark"]' in css or ":root" in css


def test_connexion_page_exposes_theme_and_footer(client):
    response = client.get("/connexion")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert 'data-theme="' in body
    assert "theme-toggle" in body
    assert "Passer au thème" in body
    assert "header-tools" in body
    assert "skip-link" in body
    assert "Aller au contenu" in body
    assert "Exercices du TP" not in body
    assert "Mentions légales" in body
    assert "Confidentialité" in body
    assert "not endorsed or certified by TMDB" in body
    assert "fonts.googleapis.com" not in body
    assert "RT0705 — Vidéothèque" not in body
    assert ">Vidéothèque<" in body


def test_layout_shell_is_full_width():
    css = (ROOT / "app" / "static" / "css" / "style.css").read_text(encoding="utf-8")
    assert "width: min(960px" not in css
    assert ".site-header" in css
    assert "width: 100%" in css
    assert ".header-tools" in css
    base = (ROOT / "app" / "templates" / "base.html").read_text(encoding="utf-8")
    assert "header-tools" in base
    assert 'aria-current="page"' in base
    assert "account-menu" in base
    assert "admin_subnav.html" in base


def test_legal_pages_are_public(client):
    mentions = client.get("/mentions-legales")
    privacy = client.get("/confidentialite")
    assert mentions.status_code == 200
    assert privacy.status_code == 200
    assert "Mentions légales" in mentions.get_data(as_text=True)
    assert "Confidentialité" in privacy.get_data(as_text=True)
