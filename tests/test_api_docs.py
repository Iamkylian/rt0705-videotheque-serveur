"""Admin Swagger UI page, OpenAPI proxy, and asset whitelist."""

from __future__ import annotations

from tests.helpers import login_session


def test_admin_api_docs_page_ok(client):
    login_session(client, role="admin")
    response = client.get("/admin/api-docs")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert 'data-spec-url="' in html
    assert "/admin/api-docs/openapi.yaml" in html
    assert "swagger-init.js" in html
    assert "swagger-ui-bundle.js" in html


def test_user_api_docs_forbidden(client):
    login_session(client, role="user")
    response = client.get("/admin/api-docs")
    assert response.status_code == 403


def test_anonymous_api_docs_redirects_to_connexion(client):
    response = client.get("/admin/api-docs")
    assert response.status_code in (302, 303)
    assert "/connexion" in (response.headers.get("Location") or "")


def test_openapi_proxy_returns_yaml(client, mock_api):
    login_session(client, role="admin")
    mock_api.enqueue(
        "GET",
        "/api/v1/openapi.yaml",
        text_body="openapi: 3.0.3\ninfo:\n  title: RT0705\n",
    )
    response = client.get("/admin/api-docs/openapi.yaml")
    assert response.status_code == 200
    assert response.mimetype == "application/yaml"
    assert response.headers.get("Cache-Control") == "no-store"
    assert "openapi: 3.0.3" in response.get_data(as_text=True)
    assert mock_api.calls
    accept = mock_api.calls[0]["headers"].get("Accept", "")
    assert "application/yaml" in accept


def test_swagger_asset_not_whitelisted_is_404(client):
    login_session(client, role="admin")
    response = client.get("/admin/api-docs/assets/swagger-ui.js")
    assert response.status_code == 404


def test_swagger_asset_path_traversal_is_404(client):
    login_session(client, role="admin")
    response = client.get("/admin/api-docs/assets/../app/config.py")
    assert response.status_code == 404
