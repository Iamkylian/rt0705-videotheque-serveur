"""P2-5: admin dashboard, catalogue export, password reset."""

from __future__ import annotations

from tests.helpers import login_session


def test_admin_dashboard_shows_stats_and_bars(client, mock_api):
    login_session(client, role="admin")
    mock_api.enqueue(
        "GET",
        "/api/v1/admin/statistiques",
        status_code=200,
        json_body={
            "films": 12,
            "comptes": {"actifs": 4, "inactifs": 1},
            "par_genre": {"Drama": 5, "Action": 3},
            "par_type_support": {"physique": 7, "numerique": 5},
            "par_decennie": {"2010": 4, "2020": 8},
        },
    )
    response = client.get("/admin")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "12" in body
    assert "Drama" in body
    assert "Exporter le catalogue" in body
    assert 'style="width: 100%;"' in body or "width: 100%" in body


def test_admin_export_films_json(client, mock_api):
    login_session(client, role="admin")
    mock_api.enqueue(
        "GET",
        "/api/v1/admin/export/films",
        status_code=200,
        json_body=[{"titre": "Inception", "annee": 2010}],
    )
    response = client.get("/admin/export/films")
    assert response.status_code == 200
    assert response.mimetype == "application/json"
    assert "attachment" in response.headers.get("Content-Disposition", "")
    assert b"Inception" in response.data


def test_admin_password_reset(client, mock_api):
    login_session(client, role="admin")
    with client.session_transaction() as sess:
        csrf = sess["csrf_token"]

    user_id = "aaaaaaaaaaaaaaaaaaaaaaaa"
    mock_api.enqueue(
        "POST",
        f"/api/v1/admin/utilisateurs/{user_id}/mot-de-passe",
        status_code=204,
        json_body=None,
    )
    response = client.post(
        f"/admin/utilisateurs/{user_id}/mot-de-passe",
        data={
            "csrf_token": csrf,
            "nouveau_mot_de_passe": "reset-password-12",
            "confirmation": "reset-password-12",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert "/admin/utilisateurs" in (response.headers.get("Location") or "")


def test_admin_dashboard_requires_admin(client):
    login_session(client, role="user")
    response = client.get("/admin", follow_redirects=False)
    assert response.status_code == 403
