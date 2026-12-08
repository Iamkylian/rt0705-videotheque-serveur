"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Dedicated app data dir (avoid Bandit B108 on hardcoded /tmp).
_DEFAULT_SESSION_DIR = Path("/var/lib/rt0705/flask-sessions")


class Config:
    SECRET_KEY = os.environ["SECRET_KEY"]
    API_BASE_URL = os.environ.get("API_BASE_URL", "http://10.11.14.76:5000").rstrip("/")
    API_TIMEOUT_SECONDS = float(os.environ.get("API_TIMEOUT_SECONDS", "3"))
    # Lab CA PEM to verify the API certificate (container path, e.g. /app/certs/lab-ca.crt).
    # Accepts API_CA_FILE or legacy alias API_CA_CERT.
    API_CA_FILE = (
        os.environ.get("API_CA_FILE", "").strip()
        or os.environ.get("API_CA_CERT", "").strip()
    )
    # Optional mTLS client certificate/key presented to the API.
    API_CLIENT_CERT = os.environ.get("API_CLIENT_CERT", "").strip()
    API_CLIENT_KEY = os.environ.get("API_CLIENT_KEY", "").strip()
    # Build-time git short SHA (Dockerfile ARG/ENV); truncated to 7 chars for display.
    GIT_SHA = os.environ.get("GIT_SHA", "dev")
    # Vendored Swagger UI assets (not under /app/app — compose.dev bind-mount would hide them).
    SWAGGER_UI_DIR = os.environ.get("SWAGGER_UI_DIR", "/app/vendor/swagger-ui")

    # Server-side browser sessions (cookie stores only a session id).
    SESSION_TYPE = "filesystem"
    SESSION_FILE_DIR = os.environ.get("SESSION_FILE_DIR", str(_DEFAULT_SESSION_DIR))
    # 12 h lifetime (P3-4); permanent flag makes PERMANENT_SESSION_LIFETIME apply.
    SESSION_PERMANENT = True
    PERMANENT_SESSION_LIFETIME = int(os.environ.get("PERMANENT_SESSION_LIFETIME", str(12 * 3600)))
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # Must be 1 behind nginx HTTPS (P3-3 / P3-4).
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"
    # Compose.dev bind-mounts ./app; reload Jinja when templates change on disk.
    TEMPLATES_AUTO_RELOAD = os.environ.get("TEMPLATES_AUTO_RELOAD", "0") == "1"


def short_version(git_sha: str | None) -> str:
    """Return the first 7 characters of GIT_SHA for UI /health."""
    value = (git_sha or "dev").strip() or "dev"
    return value[:7]
