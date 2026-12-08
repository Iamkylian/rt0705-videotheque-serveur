# 03 — Tests automatisés (frontend)

Suite exécutée dans l’image Docker `target: test` (`ruff` puis `pytest -q`).

## Compte exact

Sur l’hôte, `pytest` n’est pas installé hors conteneur. Dénombrement des fonctions
`def test_*` dans `tests/` :

```text
53
```

Dernière exécution observée (image `rt0705-web-test`) : **53 passed**. Pour rejouer
`pytest --collect-only -q` :

```bash
sudo docker build --target test -t rt0705-web-test . \
  && sudo docker run --rm rt0705-web-test \
  sh -c 'export SECRET_KEY=test-only-not-for-production API_BASE_URL=http://127.0.0.1:9 SESSION_FILE_DIR=/tmp/rt0705-flask-sessions-test && pytest --collect-only -q'
```

## Mock API — `ApiRequestMock` (`tests/conftest.py`)

- Remplace `app.services.api_client.requests.request`.
- File d’attente `enqueue(method, path_contains, status_code=…, json_body=…, text_body=…, exc=…)`.
- `text_body` renseigne `response.text` (nécessaire pour `get_text` / OpenAPI YAML).
- Fixture `mock_api` ; sessions via `tests.helpers.login_session(role=…)`.

Aucun appel réseau réel vers l’API pendant les tests comportementaux.

## Fichiers de test et ce qu’ils prouvent

| Fichier | Nb | Ce qui est prouvé |
|---|---:|---|
| `test_p1_no_info_leak.py` | 2 | `api_errors` ne passe pas `str(exc)` aux templates ; `/statut` admin + pas d’`API_BASE_URL` dans le code de route |
| `test_security.py` | 5 | POST sans CSRF → 400 ; anonyme `/films` → `/connexion` ; API 401 → session vidée + redirect ; page 503 sans détails internes ; `/statut` interdit aux users |
| `test_version.py` | 4 | `short_version` 7 car. ; footer ; `/health` avec `version` + `api_version` ; `api_version` null si API sans champ |
| `test_visual_shell.py` | 4 | Pas de Google Fonts ; woff2 locaux ; thème/footer sur connexion ; pages légales publiques |
| `test_films_ui.py` | 2 | Grille catalogue + conservation des filtres ; fiche backdrop + lien bande-annonce |
| `test_tmdb_admin.py` | 3 | Recherche TMDB admin ; préremplissage `nouveau?tmdb_id=` ; user → 403 |
| `test_espace.py` | 4 | Onglet vus ; stats + export RGPD ; changement MDP + suppression compte ; login requis |
| `test_admin_dashboard.py` | 4 | Stats/barres ; export JSON films ; reset MDP utilisateur ; dashboard admin only |
| `test_admin_journal.py` | 3 | Liste + `X-Forwarded-For` ; filtre/pagination ; admin only |
| `test_legal.py` | 2 | Contenu mentions ; sections RGPD confidentialité |
| `test_totp.py` | 3 | Login MFA → TOTP succès ; enrôlement QR + activation ; user interdit sur `/espace/totp` |
| `test_nginx_csp.py` | 5 | TLS/headers/limit_req nginx ; location `/admin/api-docs` + CSP `unsafe-inline` styles uniquement ; compose prod (nginx, pas 8080) ; templates sans handlers/scripts inline ; session 12 h |
| `test_firewall_script.py` | 1 | Script UFW + DOCKER-USER couvre les exigences plan (lecture fichier) |
| `test_deploy.py` | 5 | compose.dev build/mount ; `deploy.sh` health/version ; pin SHA (jamais `latest` stocké comme tag de vérité) ; `short_version` ; `.gitignore` état deploy |
| `test_api_docs.py` | 6 | Page admin 200 + `data-spec-url` ; user 403 ; anonyme → connexion ; proxy YAML ; asset hors whitelist 404 ; path traversal 404 |

**Total : 53.**

## Non couvert (vérification manuelle / navigateur)

- Rendu réel Swagger UI (CSP DevTools, absence de « Try it out », charge de la spec live).
- Parcours multi-comptes dans des sessions navigateur distinctes (indépendance des suivis).
- TLS réel nginx ↔ navigateur, mTLS frontend ↔ API, révocation CRL.
- Pare-feu UFW/DOCKER-USER et scans `nmap` hors/avec VPN.
- Déploiement GHCR de bout en bout (`deploy.sh` / rollback) sur la VM.
- Accessibilité, perf, tests E2E Playwright/Cypress (absents du dépôt).
- Contenu exact de `docs/contract/openapi.yaml` vs API déployée (contrat figé local).
