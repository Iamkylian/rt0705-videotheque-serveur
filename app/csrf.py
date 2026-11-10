"""Simple CSRF token helpers for HTML forms."""

from __future__ import annotations

import secrets

from flask import session


_SESSION_KEY = "csrf_token"


def ensure_csrf_token() -> str:
    token = session.get(_SESSION_KEY)
    if not isinstance(token, str) or not token:
        token = secrets.token_urlsafe(32)
        session[_SESSION_KEY] = token
    return token


def validate_csrf_token(submitted: str | None) -> bool:
    expected = session.get(_SESSION_KEY)
    if not isinstance(expected, str) or not expected:
        return False
    if not isinstance(submitted, str) or not submitted:
        return False
    return secrets.compare_digest(expected, submitted)
