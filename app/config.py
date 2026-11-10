"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

_DEFAULT_SESSION_DIR = Path("/tmp/rt0705-flask-sessions")


class Config:
    SECRET_KEY = os.environ["SECRET_KEY"]
    API_BASE_URL = os.environ.get("API_BASE_URL", "http://10.11.14.76:5000").rstrip("/")
    API_TIMEOUT_SECONDS = float(os.environ.get("API_TIMEOUT_SECONDS", "3"))

    # Server-side browser sessions (cookie stores only a session id).
    SESSION_TYPE = "filesystem"
    SESSION_FILE_DIR = os.environ.get("SESSION_FILE_DIR", str(_DEFAULT_SESSION_DIR))
    SESSION_PERMANENT = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # HTTP over RemoteLabz VPN in the lab; set true only behind HTTPS.
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"
