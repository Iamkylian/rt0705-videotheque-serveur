"""Shared fixtures: Flask app + mocked API HTTP client."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any
from unittest.mock import MagicMock

# Config reads SECRET_KEY at import time.
os.environ.setdefault("SECRET_KEY", "test-only-not-for-production")
os.environ.setdefault("API_BASE_URL", "http://api.test")
os.environ.setdefault("SESSION_FILE_DIR", "/tmp/rt0705-flask-sessions-test")

import pytest  # noqa: E402

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-only-not-for-production"
    API_BASE_URL = "http://api.test"
    SESSION_COOKIE_SECURE = False
    GIT_SHA = "abcdef1234567890"


@dataclass
class _QueuedResponse:
    method: str
    path_contains: str
    status_code: int = 200
    json_body: Any = None
    text_body: str | None = None
    exc: BaseException | None = None


@dataclass
class ApiRequestMock:
    """Stand-in for ``requests.request`` used by ``app.services.api_client``."""

    queue: list[_QueuedResponse] = field(default_factory=list)
    calls: list[dict[str, Any]] = field(default_factory=list)

    def enqueue(
        self,
        method: str,
        path_contains: str,
        *,
        status_code: int = 200,
        json_body: Any = None,
        text_body: str | None = None,
        exc: BaseException | None = None,
    ) -> None:
        self.queue.append(
            _QueuedResponse(
                method=method.upper(),
                path_contains=path_contains,
                status_code=status_code,
                json_body=json_body,
                text_body=text_body,
                exc=exc,
            )
        )

    def __call__(self, method: str, url: str, **kwargs: Any) -> MagicMock:
        self.calls.append({"method": method, "url": url, **kwargs})
        method_u = method.upper()
        for index, item in enumerate(self.queue):
            if item.method != method_u:
                continue
            if item.path_contains not in url:
                continue
            self.queue.pop(index)
            if item.exc is not None:
                raise item.exc
            response = MagicMock()
            response.status_code = item.status_code
            if item.text_body is not None:
                response.content = item.text_body.encode("utf-8")
                response.text = item.text_body
                response.json.side_effect = ValueError("not json")
            elif item.json_body is None and item.status_code == 204:
                response.content = b""
                response.text = ""
                response.json.side_effect = ValueError("no body")
            else:
                payload = item.json_body if item.json_body is not None else {}
                raw = b"{}" if payload == {} else b'{"ok":true}'
                response.content = raw
                response.text = raw.decode("utf-8")
                response.json.return_value = payload
            return response
        raise AssertionError(f"Unexpected API call: {method_u} {url} (queue={self.queue!r})")

@pytest.fixture
def app(tmp_path):
    session_dir = tmp_path / "sessions"
    session_dir.mkdir()

    class C(TestConfig):
        SESSION_FILE_DIR = str(session_dir)

    application = create_app(C)
    return application


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def mock_api(monkeypatch) -> ApiRequestMock:
    stub = ApiRequestMock()
    monkeypatch.setattr("app.services.api_client.requests.request", stub)
    return stub

