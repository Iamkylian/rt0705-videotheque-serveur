"""P3-3: nginx TLS proxy config + CSP-friendly templates (no inline JS)."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_nginx_config_has_tls_headers_and_limit_req():
    conf = (ROOT / "deploy" / "nginx" / "default.conf").read_text(encoding="utf-8")
    assert "listen 443 ssl" in conf
    assert "ssl_certificate     /etc/nginx/certs/web.crt;" in conf
    assert "ssl_certificate_key /etc/nginx/certs/web.key;" in conf
    assert "frontend.crt" not in conf
    assert "frontend.key" not in conf
    assert "return 301 https://" in conf
    assert "Strict-Transport-Security" in conf
    assert "X-Content-Type-Options" in conf
    assert "X-Frame-Options" in conf
    assert "Referrer-Policy" in conf
    assert "Content-Security-Policy" in conf
    assert "image.tmdb.org" in conf
    assert "frame-ancestors 'none'" in conf
    assert "form-action 'self'" in conf
    assert "limit_req_zone" in conf
    assert "rate=5r/m" in conf
    assert "burst=5" in conf
    assert "location = /connexion" in conf
    assert "location ^~ /connexion/totp" in conf


def test_nginx_api_docs_location_repeats_headers_and_limits_csp():
    conf = (ROOT / "deploy" / "nginx" / "default.conf").read_text(encoding="utf-8")
    assert "location ^~ /admin/api-docs" in conf

    start = conf.index("location ^~ /admin/api-docs")
    end = conf.index("location / {", start)
    location = conf[start:end]

    assert 'Strict-Transport-Security "max-age=31536000"' in location
    assert 'X-Content-Type-Options "nosniff"' in location
    assert 'X-Frame-Options "DENY"' in location
    assert 'Referrer-Policy "same-origin"' in location
    assert "Content-Security-Policy" in location
    assert "style-src 'self' 'unsafe-inline'" in location
    assert "img-src 'self' data:" in location
    assert "frame-ancestors 'none'" in location
    assert "form-action 'self'" in location
    assert "proxy_pass http://flask_web" in location
    assert "proxy_params.inc" in location

    assert conf.count("'unsafe-inline'") == 1
    assert "'unsafe-inline'" in location
    assert "'unsafe-eval'" not in conf


def test_compose_publishes_nginx_not_flask():
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert "rt0705-nginx" in compose
    assert '"443:443"' in compose
    assert '"80:80"' in compose
    assert '"8080:8080"' not in compose
    assert "flask_sessions" in compose
    assert "ghcr.io/iamkylian/rt0705-videotheque-serveur" in compose
    assert "IMAGE_TAG" in compose
    assert "build:" not in compose
    assert "./app:/app/app" not in compose


def test_templates_have_no_inline_handlers_or_scripts():
    base = (ROOT / "app" / "templates" / "base.html").read_text(encoding="utf-8")
    assert "theme-boot.js" in base
    assert "confirm.js" in base
    assert re.search(r"<script(?![^>]*\bsrc=)", base) is None

    for path in (ROOT / "app" / "templates").rglob("*.html"):
        text = path.read_text(encoding="utf-8")
        assert "onsubmit=" not in text, path.name
        assert "onclick=" not in text, path.name


def test_templates_have_no_inline_style_attributes():
    """CSP default-src 'self' blocks style= attributes; keep templates clean."""
    offenders: list[str] = []
    for path in (ROOT / "app" / "templates").rglob("*.html"):
        for line_no, line in enumerate(
            path.read_text(encoding="utf-8").splitlines(), start=1
        ):
            if re.search(r"\bstyle\s*=", line):
                offenders.append(f"{path.relative_to(ROOT)}:{line_no}: {line.strip()}")
    assert offenders == []


def test_session_lifetime_config():
    from app.config import Config

    assert Config.SESSION_PERMANENT is True
    assert Config.PERMANENT_SESSION_LIFETIME == 12 * 3600
