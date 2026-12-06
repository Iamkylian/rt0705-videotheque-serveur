"""P1-4: footer and /health expose the short frontend (and API) version."""

from __future__ import annotations

from app.config import short_version


def test_short_version_truncates_to_seven_chars():
    assert short_version("abcdef1234567890") == "abcdef1"
    assert short_version("dev") == "dev"
    assert short_version("") == "dev"
    assert short_version(None) == "dev"


def test_footer_shows_short_git_sha(client):
    response = client.get("/connexion")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "version abcdef1" in body


def test_health_includes_frontend_and_api_versions(client, mock_api):
    mock_api.enqueue(
        "GET",
        "/health",
        status_code=200,
        json_body={"status": "ok", "database": "up", "version": "deadbeefcafebabe"},
    )
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["version"] == "abcdef1"
    assert payload["api_version"] == "deadbee"
    assert payload["api"] == "up"


def test_health_api_version_null_when_api_omits_version(client, mock_api):
    mock_api.enqueue(
        "GET",
        "/health",
        status_code=200,
        json_body={"status": "ok", "database": "up"},
    )
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["version"] == "abcdef1"
    assert payload["api_version"] is None
