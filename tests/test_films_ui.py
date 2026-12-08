"""P2-2: catalogue grid + detail trailer / backdrop fields."""

from __future__ import annotations

from tests.helpers import login_session


def test_catalogue_renders_poster_grid_and_keeps_filters(client, mock_api):
    login_session(client, role="user")
    mock_api.enqueue(
        "GET",
        "/api/v1/films",
        status_code=200,
        json_body={
            "items": [
                {
                    "id": "aaaaaaaaaaaaaaaaaaaaaaaa",
                    "titre": "Film Affiche",
                    "annee": 1999,
                    "realisateur": "Ada",
                    "affiche_url": "https://image.tmdb.org/t/p/w342/x.jpg",
                    "mon_suivi": {"vu": False, "note": None},
                },
                {
                    "id": "bbbbbbbbbbbbbbbbbbbbbbbb",
                    "titre": "Sans Affiche",
                    "annee": 2001,
                    "affiche_url": None,
                    "mon_suivi": {"vu": True, "note": 4},
                },
            ],
            "pagination": {"page": 2, "pages": 3, "total": 45, "limit": 20},
        },
    )

    response = client.get("/films?q=neo&genre=Action&vu=true&sort=titre_asc&page=2")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert 'class="film-grid"' in body
    assert "https://image.tmdb.org/t/p/w342/x.jpg" in body
    assert "film-poster-fallback" in body
    assert 'name="q"' in body and 'value="neo"' in body
    assert "page=1" in body and "q=neo" in body and "genre=Action" in body
    assert "vu=true" in body and "sort=titre_asc" in body


def test_statut_nav_link_hidden_for_user(client, mock_api):
    login_session(client, role="user")
    mock_api.enqueue(
        "GET",
        "/api/v1/films",
        status_code=200,
        json_body={
            "items": [],
            "pagination": {"page": 1, "pages": 1, "total": 0, "limit": 20},
        },
    )
    response = client.get("/films")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "/statut" not in body
    assert "Démos TP" in body


def test_statut_nav_link_visible_for_admin(client, mock_api):
    login_session(client, role="admin")
    mock_api.enqueue(
        "GET",
        "/api/v1/films",
        status_code=200,
        json_body={
            "items": [],
            "pagination": {"page": 1, "pages": 1, "total": 0, "limit": 20},
        },
    )
    response = client.get("/films")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert 'href="/statut"' in body or "href='/statut'" in body or "/statut" in body
    assert "Démos TP" in body


def test_film_detail_shows_backdrop_and_trailer_link(client, mock_api):
    login_session(client, role="user")
    mock_api.enqueue(
        "GET",
        "/api/v1/films/aaaaaaaaaaaaaaaaaaaaaaaa",
        status_code=200,
        json_body={
            "id": "aaaaaaaaaaaaaaaaaaaaaaaa",
            "titre": "Matrix",
            "annee": 1999,
            "realisateur": "Wachowski",
            "genres": ["Science-fiction"],
            "duree_minutes": 136,
            "synopsis": "Neo.",
            "affiche_url": "https://image.tmdb.org/t/p/w342/poster.jpg",
            "backdrop_url": "https://image.tmdb.org/t/p/w1280/back.jpg",
            "bande_annonce_youtube": "dQw4w9WgXcQ",
            "supports": [{"id": "s1", "type": "physique", "format": "DVD", "emplacement": "B1"}],
            "mon_suivi": {"vu": False, "note": None},
        },
    )

    response = client.get("/films/aaaaaaaaaaaaaaaaaaaaaaaa")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "film-backdrop" in body
    assert "film-backdrop-photo" in body
    assert 'src="https://image.tmdb.org/t/p/w1280/back.jpg"' in body
    assert "style=" not in body
    assert 'href="https://www.youtube.com/watch?v=dQw4w9WgXcQ"' in body
    assert 'rel="noopener noreferrer"' in body
    assert 'target="_blank"' in body
    assert "Bande-annonce" in body
