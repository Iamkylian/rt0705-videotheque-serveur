"""Minimal HTTP client for the RT0705 backend API."""

from __future__ import annotations

from typing import Any

import requests
from flask import current_app


class ApiError(Exception):
    """Raised when the backend API cannot be reached or returns an error."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


def get_json(path: str) -> dict[str, Any]:
    """GET JSON from the API. `path` must start with `/`."""
    base_url = current_app.config["API_BASE_URL"]
    timeout = current_app.config["API_TIMEOUT_SECONDS"]
    url = f"{base_url}{path}"

    try:
        response = requests.get(url, timeout=timeout)
    except requests.RequestException as exc:
        raise ApiError(f"API unreachable: {exc}") from exc

    if response.status_code >= 400:
        raise ApiError(
            f"API error HTTP {response.status_code}",
            status_code=response.status_code,
        )

    try:
        payload = response.json()
    except ValueError as exc:
        raise ApiError("API returned non-JSON body") from exc

    if not isinstance(payload, dict):
        raise ApiError("API returned unexpected JSON type")
    return payload
