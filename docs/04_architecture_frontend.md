# 04 — Architecture frontend

## Application factory

`app/__init__.py` : `create_app()` charge `Config`, crée le répertoire de sessions,
active Flask-Session, enregistre les blueprints, injecte `current_user`,
`is_authenticated`, `csrf_token`, `app_version` dans les templates, et définit
`/health`, `/`, `/statut`.

Blueprints (`app/routes/`) : `auth`, `films`, `admin`, `admin_films`, `admin_users`,
`api_docs`, `demo` (préfixe `/demo`), `legal`, `espace`.

## Client API (`app/services/api_client.py`)

- Base URL : `API_BASE_URL` ; timeout : `API_TIMEOUT_SECONDS`.
- Bearer : lu dans la session serveur (`access_token`), jamais exposé au HTML/JS.
- TLS : `verify=API_CA_FILE` (CA labo) si configuré.
- mTLS : `cert=(API_CLIENT_CERT, API_CLIENT_KEY)` typiquement `frontend.crt` / `frontend.key`.
- Audit : header `X-Forwarded-For` = IP navigateur (`browser_client_ip`, premier hop du
  header entrant ou `remote_addr`).
- Helpers : `request_json` / `get_json` / `post_json` / `patch_json` / `delete_json` ;
  `get_text` pour YAML OpenAPI (`Accept: application/yaml, text/plain`, HTTP 200 seul).
- Erreurs : `ApiError(status_code, payload)` ; pas de fuite `str(exc)` vers les templates
  (`app/api_errors.handle_api_error`).

## Sessions

Flask-Session filesystem (`SESSION_FILE_DIR`, défaut `/var/lib/rt0705/flask-sessions`,
volume Docker nommé). Durée 12 h (`PERMANENT_SESSION_LIFETIME`). Cookie : HttpOnly,
SameSite=Lax, Secure si `SESSION_COOKIE_SECURE=1` (requis derrière HTTPS nginx).
Le cookie ne porte qu’un id de session ; le Bearer API reste côté serveur.

## Gestion des erreurs API

| Situation | Comportement frontend |
|---|---|
| 401 | `logout_user()` + redirect `/connexion` |
| 403 / 404 | pages d’erreur dédiées |
| 503 / indisponibilité | page 503 message générique |
| autres | page générique sans détail réseau/SSL |

Aucun traceback, URL interne ou pool HTTP affiché au navigateur.

## nginx (`deploy/nginx/default.conf`)

- Certificat **serveur** : `web.crt` / `web.key` (pas `frontend.*`).
- HTTP 80 → redirect 301 HTTPS.
- Headers globaux : HSTS, `X-Content-Type-Options nosniff`, `X-Frame-Options DENY`,
  `Referrer-Policy same-origin`, CSP
  `default-src 'self'; img-src 'self' data: https://image.tmdb.org; frame-ancestors 'none'; form-action 'self'`.
- `limit_req` 5 requêtes/min/IP, burst 5 : `location = /connexion` et
  `location ^~ /connexion/totp`.
- Location `^~ /admin/api-docs` : reprend `proxy_pass` + tous les `add_header` (sinon nginx
  annule ceux du `server`) ; CSP locale avec `style-src 'self' 'unsafe-inline'` uniquement —
  **justification** : Swagger UI (React) pose des attributs `style=` inline pour la
  coloration ; `script-src` n’autorise ni `'unsafe-inline'` ni `'unsafe-eval'`.
- Flask écoute en interne sur 8080 (`expose`) ; seuls 80/443 sont publiés.

## Swagger UI (lecture seule)

- Page admin `/admin/api-docs` ; spec via proxy `/admin/api-docs/openapi.yaml` →
  `GET /api/v1/openapi.yaml` API.
- Assets vendorisés `vendor/swagger-ui/` (`swagger-ui-dist@5.36.0`) copiés dans l’image vers
  `/app/vendor/swagger-ui` (`SWAGGER_UI_DIR`) — hors bind-mount `./app` du mode dev.
- Init : `supportedSubmitMethods: []`, `tryItOutEnabled: false`, `validatorUrl: null`.
- Conteneur `.swagger-wrap` : fond clair (lisibilité Swagger sous thème sombre du site).
- `.swagger-wrap .auth-wrapper { display: none; }` : masque Authorize (lecture seule, CSP sans style inline).

## TMDB et pages légales

- Attribution footer + logo officiel local (`tmdb-logo-official.svg`) ; CSP autorise
  `image.tmdb.org` pour les affiches.
- `/mentions-legales`, `/confidentialite` (RGPD : données, durées, droits) publiques.

## Pare-feu

Script `deploy/firewall/apply-frontend-firewall.sh` (exécution manuelle sudo) :
UFW deny incoming ; SSH ; 80/443 depuis `VPN_CIDR` (défaut `10.8.0.0/24`) ;
chaîne `DOCKER-USER` (Docker contourne UFW) + persistance `after.rules`.

## Déploiement et images

- Production : `docker-compose.yml` tire `ghcr.io/iamkylian/rt0705-videotheque-serveur:${IMAGE_TAG}` ;
  `scripts/deploy.sh` pull, healthy, vérifie `/health` avec `--cacert` (lab-ca), pin le
  `GIT_SHA` réel dans `.deployed_tag` / `.previous_tag`, rollback sans étiquette `latest`.
- Dev : `docker-compose.dev.yml` build `target: runtime` + montage `./app:/app/app`.
- Dockerfile multi-étapes : `base` → `test` → `runtime` ; user non-root **uid 10001**
  (`appuser`) ; `GIT_SHA` en ARG/ENV.
- CI GitHub Actions (`.github/workflows/ci.yml`) : Quality (ruff, bandit, pip-audit,
  Gitleaks historique complet + blocage matériaux clé, fetch-depth 0) → Test (image test) →
  Build + Trivy CRITICAL → push GHCR sur `main`.

## Découpage des sources (réel)

| Chemin | Rôle |
|---|---|
| `app/` | Code Flask (monté en dev sur `/app/app`) |
| `app/routes/` | Blueprints HTTP |
| `app/services/` | `api_client` |
| `app/templates/`, `app/static/` | Jinja2, CSS, JS, fonts, images |
| `app/data/` | `films_demo.json` (démos sujet) |
| `deploy/nginx/` | Reverse proxy TLS + CSP |
| `deploy/firewall/` | UFW + DOCKER-USER |
| `scripts/deploy.sh` | Déploiement prod GHCR |
| `vendor/swagger-ui/` | Assets Swagger (hors bind-mount `./app`) |
| `tests/` | pytest + contrôles de fichiers de config |
