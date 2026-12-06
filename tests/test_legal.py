"""P2-6: legal pages with RGPD content."""

from __future__ import annotations


def test_mentions_legales_content(client):
    response = client.get("/mentions-legales")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Mentions légales" in body
    assert "RT0705" in body
    assert "TMDB" in body
    assert "/confidentialite" in body


def test_confidentialite_rgpd_sections(client):
    response = client.get("/confidentialite")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Confidentialité" in body
    assert "Données collectées" in body
    assert "Durée de conservation" in body
    assert "Vos droits" in body
    assert "export" in body.lower() or "Export" in body
    assert "suppression" in body.lower() or "Effacement" in body
    assert "/espace" in body
