"""P3-2: TOTP MFA login challenge and admin enrollment."""

from __future__ import annotations

from tests.helpers import login_session


def test_login_mfa_challenge_then_totp_success(client, mock_api):
    with client.session_transaction() as sess:
        csrf = sess.get("csrf_token") or "csrf-test-token"
        sess["csrf_token"] = csrf

    mock_api.enqueue(
        "POST",
        "/api/v1/auth/login",
        status_code=200,
        json_body={"mfa_requis": True, "mfa_jeton": "mfa-temp-token"},
    )
    step1 = client.post(
        "/connexion",
        data={
            "csrf_token": csrf,
            "email": "admin@example.com",
            "mot_de_passe": "password-admin",
        },
        follow_redirects=False,
    )
    assert step1.status_code == 303
    assert "/connexion/totp" in (step1.headers.get("Location") or "")
    with client.session_transaction() as sess:
        assert sess.get("mfa_jeton") == "mfa-temp-token"
        assert "access_token" not in sess

    mock_api.enqueue(
        "POST",
        "/api/v1/auth/totp",
        status_code=200,
        json_body={
            "access_token": "final-token",
            "token_type": "Bearer",
            "expire_le": "2026-12-07T00:00:00Z",
            "utilisateur": {
                "id": "aaaaaaaaaaaaaaaaaaaaaaaa",
                "email": "admin@example.com",
                "nom_affiche": "Admin",
                "role": "admin",
                "actif": True,
                "totp_actif": True,
            },
        },
    )
    with client.session_transaction() as sess:
        csrf = sess["csrf_token"]
    step2 = client.post(
        "/connexion/totp",
        data={"csrf_token": csrf, "code": "123456"},
        follow_redirects=False,
    )
    assert step2.status_code == 303
    assert "/films" in (step2.headers.get("Location") or "")
    with client.session_transaction() as sess:
        assert sess.get("access_token") == "final-token"
        assert "mfa_jeton" not in sess


def test_totp_enrollment_qr_and_activation(client, mock_api):
    login_session(client, role="admin")
    with client.session_transaction() as sess:
        csrf = sess["csrf_token"]
        sess["utilisateur"]["totp_actif"] = False

    mock_api.enqueue(
        "POST",
        "/api/v1/moi/totp/enrolement",
        status_code=200,
        json_body={
            "uri": "otpauth://totp/RT0705:admin@example.com?secret=ABC",
            "qr_svg": (
                '<svg xmlns="http://www.w3.org/2000/svg">'
                '<rect width="10" height="10"/></svg>'
            ),
        },
    )
    start = client.post(
        "/espace/totp",
        data={"csrf_token": csrf, "action": "demarrer"},
        follow_redirects=False,
    )
    assert start.status_code == 200
    body = start.get_data(as_text=True)
    assert "data:image/svg+xml;base64," in body
    assert "otpauth://totp/" in body

    mock_api.enqueue(
        "POST",
        "/api/v1/moi/totp/activation",
        status_code=204,
        json_body=None,
    )
    activate = client.post(
        "/espace/totp",
        data={"csrf_token": csrf, "action": "activer", "code": "654321"},
        follow_redirects=False,
    )
    assert activate.status_code == 303
    assert "/espace" in (activate.headers.get("Location") or "")
    with client.session_transaction() as sess:
        assert sess["utilisateur"].get("totp_actif") is True
        assert "totp_enroll" not in sess


def test_totp_enrollment_forbidden_for_user(client):
    login_session(client, role="user")
    response = client.get("/espace/totp", follow_redirects=False)
    assert response.status_code == 403
