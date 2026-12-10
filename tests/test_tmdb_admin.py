"""P2-3: admin TMDB search + prefill create form."""

from __future__ import annotations

from tests.helpers import login_session


def test_tmdb_search_page_lists_results_for_admin(client, mock_api):
    login_session(client, role="admin")
    mock_api.enqueue(
        "GET",
        "/api/v1/tmdb/recherche",
        status_code=200,
        json_body={
            "items": [
                {
                    "tmdb_id": 27205,
                    "titre": "Inception",
                    "annee": 2010,
                    "affiche": "https://image.tmdb.org/t/p/w342/inception.jpg",
                }
            ]
        },
    )

    response = client.get("/admin/films/tmdb?q=Inception&annee=2010")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Inception" in body
    assert "https://image.tmdb.org/t/p/w342/inception.jpg" in body
    assert "/admin/films/nouveau?tmdb_id=27205" in body


def test_create_form_prefills_from_tmdb_detail(client, mock_api):
    login_session(client, role="admin")
    mock_api.enqueue(
        "GET",
        "/api/v1/tmdb/films/27205",
        status_code=200,
        json_body={
            "tmdb_id": 27205,
            "titre": "Inception",
            "annee": 2010,
            "realisateur": "Christopher Nolan",
            "genres": ["Science-fiction", "Action"],
            "duree_minutes": 148,
            "synopsis": "A thief who steals dreams.",
            "affiche_url": "https://image.tmdb.org/t/p/w342/inception.jpg",
            "backdrop_url": "https://image.tmdb.org/t/p/w1280/back.jpg",
            "bande_annonce_youtube": "YoHD9XEInc0",
        },
    )

    response = client.get("/admin/films/nouveau?tmdb_id=27205")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert 'value="Inception"' in body
    assert 'value="2010"' in body
    assert "Christopher Nolan" in body
    assert 'name="tmdb_id"' in body and 'value="27205"' in body
    assert "YoHD9XEInc0" in body
    assert "support_emplacement" in body


def test_tmdb_search_forbidden_for_user(client):
    login_session(client, role="user")
    response = client.get("/admin/films/tmdb?q=test")
    assert response.status_code == 403
