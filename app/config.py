"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.environ["SECRET_KEY"]
    API_BASE_URL = os.environ.get("API_BASE_URL", "http://10.11.14.76:5000").rstrip("/")
    API_TIMEOUT_SECONDS = float(os.environ.get("API_TIMEOUT_SECONDS", "3"))
