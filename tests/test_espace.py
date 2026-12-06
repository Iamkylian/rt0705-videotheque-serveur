"""P2-4: personal space tabs, password change, export, account delete."""

from __future__ import annotations

from tests.helpers import login_session


def test_espace_vus_lists_watched_films(client, mock_api):
    login_session(client, role="user")
    mock_api.enqueue(
        "GET",
        "/api/v1/moi/suivis",
        status_code=200,
        json_body={
            "items": [
                {
                    "film_id": "aaaaaaaaaaaaaaaaaaaaaaaa",
                    "titre": "Vu",
                    "annee": 1999,
                    "affiche_url": None,
                    "vu": True,
                    "note": 5,
                },
                {
                    "film_id": "bbbbbbbbbbbbbbbbbbbbbbbb",
                    "titre": "Non vu",
                    "annee": 2000,
                    "affiche_url": None,
                    "vu": False,
                    "note": None,
                },
            ]
        },
    )
    response = client.get("/espace?onglet=vus")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Vu" in body
    assert "Non vu" not in body


def test_espace_stats_and_export(client, mock_api):
    login_session(client, role="user")
    mock_api.enqueue(
        "GET",
        "/api/v1/moi/statistiques",
        status_code=200,
        json_body={"films_vus": 3, "note_moyenne": 4.5, "genre_le_plus_vu": "Drama"},
    )
    stats = client.get("/espace?onglet=stats")
    assert stats.status_code == 200
    assert "4.5" in stats.get_data(as_text=True)
    assert "Drama" in stats.get_data(as_text=True)

    mock_api.enqueue(
        "GET",
        "/api/v1/moi/export",
        status_code=200,
        json_body={"utilisateur": {"email": "u@example.com"}, "suivis": []},
    )
    export = client.get("/espace/export")
    assert export.status_code == 200
    assert export.mimetype == "application/json"
    assert "attachment" in export.headers.get("Content-Disposition", "")
    assert b"u@example.com" in export.data


def test_password_change_and_delete_account(client, mock_api):
    login_session(client, role="user")
    with client.session_transaction() as sess:
        csrf = sess["csrf_token"]

    mock_api.enqueue("POST", "/api/v1/moi/mot-de-passe", status_code=204, json_body=None)
    changed = client.post(
        "/espace/mot-de-passe",
        data={
            "csrf_token": csrf,
            "ancien_mot_de_passe": "old-password-12",
            "nouveau_mot_de_passe": "new-password-12",
            "confirmation": "new-password-12",
        },
        follow_redirects=False,
    )
    assert changed.status_code == 303

    mock_api.enqueue("DELETE", "/api/v1/moi", status_code=204, json_body=None)
    deleted = client.post(
        "/espace/supprimer",
        data={
            "csrf_token": csrf,
            "confirmation": "SUPPRIMER",
            "mot_de_passe": "new-password-12",
        },
        follow_redirects=False,
    )
    assert deleted.status_code == 303
    assert "/connexion" in (deleted.headers.get("Location") or "")
    with client.session_transaction() as sess:
        assert "access_token" not in sess


def test_espace_requires_login(client):
    response = client.get("/espace", follow_redirects=False)
    assert response.status_code == 302
    assert "/connexion" in (response.headers.get("Location") or "")
