# rt0705-videotheque-serveur

Tier de présentation Flask (VM `rt0705-frontend`, typiquement `10.11.14.77`).
Le navigateur ne parle qu’à ce service (HTTPS via nginx) ; l’API REST est sur une autre VM.
Aucun Bearer API ni secret n’est exposé au JavaScript navigateur.

## Vue d’ensemble

| Élément | Rôle |
|---|---|
| Flask (`app/`) | Sessions serveur, CSRF, formulaires, proxy API |
| nginx | TLS (`web.crt`), HSTS, CSP, `limit_req` sur login/TOTP |
| Image runtime | non-root uid 10001, `GIT_SHA` pour `/health` et footer |
| Pare-feu | 80/443 depuis le VPN ; chaîne DOCKER-USER |
| CI | Quality → Test → Build/Trivy → GHCR (`main`) |

## Certificats (`certs/`, non versionnés)

| Fichier | Rôle |
|---|---|
| `lab-ca.crt` | CA du labo (vérif TLS nginx + API) |
| `web.crt` / `web.key` | Certificat **serveur** nginx |
| `frontend.crt` / `frontend.key` | Certificat **client** mTLS vers l’API |

Ne pas servir `frontend.*` comme certificat nginx (EKU client-only).

## Production

```bash
sudo ./scripts/deploy.sh <tag>          # SHA complet/court ou latest
sudo ./scripts/deploy.sh --rollback     # revient à .previous_tag
```

Le script tire l’image GHCR, relance `web` (+ nginx), attend healthy, puis vérifie
`https://127.0.0.1/health` avec `--cacert certs/lab-ca.crt`.
`.deployed_tag` / `.previous_tag` stockent le **SHA réel** du conteneur, jamais
l’étiquette mobile `latest` comme vérité de rollback.

## Développement

```bash
sudo GIT_SHA=$(git rev-parse HEAD) docker compose -f docker-compose.dev.yml up -d --build
```

Build local (`target: runtime`) + montage `./app:/app/app`. Les assets Swagger restent
dans l’image sous `/app/vendor/swagger-ui` (hors bind-mount).

Tests :

```bash
sudo docker build --target test -t rt0705-web-test . && sudo docker run --rm rt0705-web-test
```

## Vérification `/health`

```bash
curl -fsS --cacert certs/lab-ca.crt https://127.0.0.1/health
```

JSON : `version` = 7 premiers caractères du `GIT_SHA` ; état API (`api`, `api_version`).
Le pied de page HTML affiche la même version courte.

## Documentation API (admin)

Page Swagger UI lecture seule : `/admin/api-docs`.

- Spec via proxy frontend (`GET /api/v1/openapi.yaml` côté serveur) — le navigateur
  n’appelle pas l’API.
- Assets `swagger-ui-dist@5.36.0` vendorisés (`vendor/swagger-ui/`), aucun CDN.
- Aucun « Try it out » (`supportedSubmitMethods: []`).
- Bouton Authorize masqué en CSS (page en lecture seule).

## Exercices du sujet

Trois pages pédagogiques, accessibles sans authentification (pas d’index `/demo/`) :

- `/demo/page-simple` — page HTML minimale rendue par un template Jinja2.
- `/demo/formulaire` — formulaire titre/année validé en Python, puis rendu du résultat.
- `/demo/films-json` — liste de films lue depuis un fichier JSON local et affichée en Jinja.

## Pare-feu

```bash
sudo VPN_CIDR=10.8.0.0/24 ./deploy/firewall/apply-frontend-firewall.sh
```

UFW : deny incoming ; SSH ; 80/443 depuis le CIDR VPN ; règles `DOCKER-USER` persistées.

## Documentation

| Document | Contenu |
|---|---|
| [`docs/01_pages_parcours.md`](docs/01_pages_parcours.md) | Routes et parcours user / admin |
| [`docs/02_formulaires_et_interactions.md`](docs/02_formulaires_et_interactions.md) | Formulaires, CSRF, JS |
| [`docs/03_tests_ui.md`](docs/03_tests_ui.md) | Suite pytest (53) et non-couvert |
| [`docs/04_architecture_frontend.md`](docs/04_architecture_frontend.md) | Factory, API client, nginx, deploy |
| [`docs/SECURITE.md`](docs/SECURITE.md) | Menaces et mesures |
| [`docs/PLAN.md`](docs/PLAN.md) | Plan de réalisation |
| [`docs/contract/`](docs/contract/) | Copie figée OpenAPI (contrat) |
| [`CONCEPTION_V2.md`](CONCEPTION_V2.md) | Conception produit (référence) |
