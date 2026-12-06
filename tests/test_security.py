"""P1-3 behavioural security tests for the presentation tier."""

from __future__ import annotations

from tests.helpers import connection_error, login_session


def test_post_without_csrf_returns_400(client):
    login_session(client, role="user")
    response = client.post("/films/film-1/mon-suivi", data={"vu": "on"}, follow_redirects=False)
    assert response.status_code == 400
    assert b"CSRF" in response.data


def test_anonymous_films_redirects_to_connexion(client):
    response = client.get("/films", follow_redirects=False)
    assert response.status_code == 302
    assert "/connexion" in (response.headers.get("Location") or "")


def test_api_401_clears_session_and_redirects(client, mock_api):
    login_session(client, role="user", token="stale-token")
    mock_api.enqueue(
        "GET",
        "/api/v1/films",
        status_code=401,
        json_body={"error": {"message": "unauthorized"}},
    )

    response = client.get("/films", follow_redirects=False)
    assert response.status_code == 302
    assert "/connexion" in (response.headers.get("Location") or "")

    with client.session_transaction() as sess:
        assert "access_token" not in sess
        assert "utilisateur" not in sess


def test_503_page_has_no_internal_details(client, mock_api):
    login_session(client, role="user")
    mock_api.enqueue(
        "GET",
        "/api/v1/films",
        exc=connection_error("HTTPConnectionPool(host='10.11.14.76', port=5000)"),
    )

    response = client.get("/films", follow_redirects=False)
    assert response.status_code == 503
    body = response.get_data(as_text=True)
    assert "Service momentanément indisponible" in body
    assert "10.11" not in body
    assert "HTTPConnectionPool" not in body
    assert "Traceback" not in body


def test_statut_forbidden_for_user(client, mock_api):
    login_session(client, role="user")
    response = client.get("/statut", follow_redirects=False)
    assert response.status_code == 403
    body = response.get_data(as_text=True)
    assert "API_BASE_URL" not in body
    assert "10.11" not in body
