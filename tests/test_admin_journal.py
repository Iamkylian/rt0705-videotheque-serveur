"""P3-1: admin audit journal filter/pagination + X-Forwarded-For."""

from __future__ import annotations

from tests.helpers import login_session


def test_admin_journal_lists_events_and_forwards_client_ip(client, mock_api):
    login_session(client, role="admin")
    mock_api.enqueue(
        "GET",
        "/api/v1/admin/journal",
        status_code=200,
        json_body={
            "items": [
                {
                    "id": "aaaaaaaaaaaaaaaaaaaaaaaa",
                    "date": "2026-12-06T14:00:00Z",
                    "evenement": "login_success",
                    "resultat": "success",
                    "ip_source": "10.8.0.12",
                    "cible": "admin@example.com",
                    "acteur_id": "bbbbbbbbbbbbbbbbbbbbbbbb",
                }
            ],
            "pagination": {"page": 1, "limit": 20, "total": 1, "pages": 1},
        },
    )
    response = client.get(
        "/admin/journal",
        headers={"X-Forwarded-For": "10.8.0.55"},
    )
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "login_success" in body
    assert "10.8.0.12" in body
    assert mock_api.calls
    sent = mock_api.calls[0]["headers"]
    assert sent.get("X-Forwarded-For") == "10.8.0.55"


def test_admin_journal_filter_and_pagination(client, mock_api):
    login_session(client, role="admin")
    mock_api.enqueue(
        "GET",
        "/api/v1/admin/journal",
        status_code=200,
        json_body={
            "items": [
                {
                    "id": "cccccccccccccccccccccccc",
                    "date": "2026-12-06T15:00:00Z",
                    "evenement": "login_failure",
                    "resultat": "failure",
                    "ip_source": None,
                    "cible": "x@example.com",
                    "acteur_id": None,
                }
            ],
            "pagination": {"page": 2, "limit": 20, "total": 25, "pages": 2},
        },
    )
    response = client.get("/admin/journal?evenement=login_failure&page=2")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "login_failure" in body
    assert "Page 2 / 2" in body
    params = mock_api.calls[0].get("params") or {}
    assert params.get("evenement") == "login_failure"
    assert params.get("page") == 2


def test_admin_journal_requires_admin(client):
    login_session(client, role="user")
    response = client.get("/admin/journal", follow_redirects=False)
    assert response.status_code == 403
