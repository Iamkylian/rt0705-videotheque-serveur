"""HTTP client for the RT0705 backend API (Bearer token stays server-side)."""

from __future__ import annotations

from typing import Any

import requests
from flask import current_app, session


class ApiError(Exception):
    """Raised when the backend API cannot be reached or returns an error."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        payload: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload or {}


def _headers(auth: bool) -> dict[str, str]:
    headers = {"Accept": "application/json"}
    if auth:
        token = session.get("access_token")
        if token:
            headers["Authorization"] = f"Bearer {token}"
    return headers


def _parse_body(response: requests.Response) -> Any:
    if response.status_code == 204 or not response.content:
        return None
    try:
        return response.json()
    except ValueError as exc:
        raise ApiError("API returned non-JSON body", status_code=response.status_code) from exc


def request_json(
    method: str,
    path: str,
    *,
    json_body: dict[str, Any] | None = None,
    params: dict[str, Any] | None = None,
    auth: bool = True,
    expected: tuple[int, ...] = (200, 201, 204),
) -> Any:
    """Call the API. `path` must start with `/`."""
    base_url = current_app.config["API_BASE_URL"]
    timeout = current_app.config["API_TIMEOUT_SECONDS"]
    url = f"{base_url}{path}"
    headers = _headers(auth)
    if json_body is not None:
        headers["Content-Type"] = "application/json"

    try:
        response = requests.request(
            method=method.upper(),
            url=url,
            json=json_body,
            params=params,
            headers=headers,
            timeout=timeout,
        )
    except requests.RequestException as exc:
        raise ApiError(f"API unreachable: {exc}") from exc

    payload = _parse_body(response)
    if response.status_code not in expected:
        message = "API error"
        error_obj = payload.get("error") if isinstance(payload, dict) else None
        if isinstance(error_obj, dict) and error_obj.get("message"):
            message = str(error_obj["message"])
        else:
            message = f"API error HTTP {response.status_code}"
        raise ApiError(
            message,
            status_code=response.status_code,
            payload=payload if isinstance(payload, dict) else {},
        )
    return payload


def get_json(path: str, *, auth: bool = False, params: dict[str, Any] | None = None) -> Any:
    return request_json("GET", path, auth=auth, params=params, expected=(200,))


def post_json(
    path: str,
    json_body: dict[str, Any] | None = None,
    *,
    auth: bool = True,
    expected: tuple[int, ...] = (200, 201),
) -> Any:
    return request_json(
        "POST",
        path,
        json_body=json_body,
        auth=auth,
        expected=expected,
    )


def patch_json(path: str, json_body: dict[str, Any], *, auth: bool = True) -> Any:
    return request_json("PATCH", path, json_body=json_body, auth=auth, expected=(200,))


def delete_json(path: str, *, auth: bool = True) -> Any:
    return request_json("DELETE", path, auth=auth, expected=(200, 204))
