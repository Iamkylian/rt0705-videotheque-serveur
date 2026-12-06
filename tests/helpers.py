"""Small helpers shared by behavioural tests."""

from __future__ import annotations

import requests


def login_session(client, *, role: str = "user", token: str = "test-token") -> None:
    with client.session_transaction() as sess:
        sess["access_token"] = token
        sess["utilisateur"] = {
            "id": "u-test",
            "email": f"{role}@example.com",
            "nom_affiche": role.title(),
            "role": role,
            "actif": True,
            "totp_actif": False,
        }
        sess["csrf_token"] = "csrf-test-token"


def connection_error(message: str = "Connection refused") -> requests.ConnectionError:
    return requests.ConnectionError(message)
