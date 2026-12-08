"""HTTP client for the RT0705 backend API (Bearer token stays server-side)."""

from __future__ import annotations

from typing import Any

import requests
from flask import current_app, has_request_context, request, session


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


def browser_client_ip() -> str | None:
    """Best-effort browser IP for audit forwarding (never log secrets)."""
    if not has_request_context():
        return None
    forwarded = (request.headers.get("X-Forwarded-For") or "").strip()
    if forwarded:
        first = forwarded.split(",")[0].strip()
        if first:
            return first
    remote = (request.remote_addr or "").strip()
    return remote or None


def _headers(auth: bool) -> dict[str, str]:
    headers = {"Accept": "application/json"}
    if auth:
        token = session.get("access_token")
        if token:
            headers["Authorization"] = f"Bearer {token}"
    client_ip = browser_client_ip()
    if client_ip:
        headers["X-Forwarded-For"] = client_ip
    return headers


def _parse_body(response: requests.Response) -> Any:
    if response.status_code == 204 or not response.content:
        return None
    try:
        return response.json()
    except ValueError as exc:
        raise ApiError("API returned non-JSON body", status_code=response.status_code) from exc


def _tls_verify() -> bool | str:
    """Return requests `verify` value: CA path or True."""
    ca_file = current_app.config.get("API_CA_FILE") or ""
    if isinstance(ca_file, str) and ca_file.strip():
        return ca_file.strip()
    return True


def _tls_client_cert() -> tuple[str, str] | None:
    """Return requests `cert=(crt, key)` when mTLS files are configured."""
    crt = current_app.config.get("API_CLIENT_CERT") or ""
    key = current_app.config.get("API_CLIENT_KEY") or ""
    if isinstance(crt, str) and isinstance(key, str) and crt.strip() and key.strip():
        return (crt.strip(), key.strip())
    return None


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

    request_kwargs: dict[str, Any] = {
        "method": method.upper(),
        "url": url,
        "json": json_body,
        "params": params,
        "headers": headers,
        "timeout": timeout,
        "verify": _tls_verify(),
    }
    client_cert = _tls_client_cert()
    if client_cert is not None:
        request_kwargs["cert"] = client_cert

    try:
        response = requests.request(**request_kwargs)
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


def get_text(path: str, *, auth: bool = True) -> str:
    """GET a text/YAML body from the API. Only HTTP 200 is accepted."""
    base_url = current_app.config["API_BASE_URL"]
    timeout = current_app.config["API_TIMEOUT_SECONDS"]
    url = f"{base_url}{path}"
    headers = _headers(auth)
    headers["Accept"] = "application/yaml, text/plain"

    request_kwargs: dict[str, Any] = {
        "method": "GET",
        "url": url,
        "headers": headers,
        "timeout": timeout,
        "verify": _tls_verify(),
    }
    client_cert = _tls_client_cert()
    if client_cert is not None:
        request_kwargs["cert"] = client_cert

    try:
        response = requests.request(**request_kwargs)
    except requests.RequestException as exc:
        raise ApiError(f"API unreachable: {exc}") from exc

    if response.status_code != 200:
        raise ApiError(
            f"API error HTTP {response.status_code}",
            status_code=response.status_code,
        )
    return response.text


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


def delete_json(
    path: str,
    json_body: dict[str, Any] | None = None,
    *,
    auth: bool = True,
    expected: tuple[int, ...] = (200, 204),
) -> Any:
    return request_json(
        "DELETE",
        path,
        json_body=json_body,
        auth=auth,
        expected=expected,
    )
