# rt0705-videotheque-serveur

Tier de présentation Flask (VM `rt0705-frontend`). Le navigateur ne parle qu’à ce service ; l’API REST est sur une autre VM.

## Certificats (`certs/`)

Fichiers attendus (non versionnés) :

| Fichier | Rôle |
|---|---|
| `lab-ca.crt` | CA du labo (vérif TLS nginx + API) |
| `web.crt` / `web.key` | Certificat **serveur** nginx (HTTPS public) |
| `frontend.crt` / `frontend.key` | Certificat **client** mTLS vers l’API |

Ne pas servir `frontend.*` comme certificat nginx : EKU client-only.

## Production

Image GHCR, pas de build local :

```bash
sudo ./scripts/deploy.sh <tag>          # SHA complet/court ou latest
sudo ./scripts/deploy.sh --rollback     # revient à .previous_tag
```

Le script tire l’image, relance `web` (+ nginx), attend healthy, puis vérifie
`https://127.0.0.1/health` avec `--cacert certs/lab-ca.crt` (échec TLS = échec du deploy).
`.deployed_tag` / `.previous_tag` stockent le **SHA réel** (`GIT_SHA` du conteneur), jamais
l’étiquette mobile `latest`. `--rollback` refuse si `.previous_tag` est vide, vaut `latest`,
ou est identique à `.deployed_tag`. Pas de `docker login` dans le script.

## Développement

```bash
sudo GIT_SHA=$(git rev-parse HEAD) docker compose -f docker-compose.dev.yml up -d --build
```

Build local (`target: runtime`) + montage `./app`.

## Vérification `/health`

```bash
curl -fsS --cacert certs/lab-ca.crt https://127.0.0.1/health
```

JSON attendu : `version` = 7 premiers caractères du `GIT_SHA` de l’image, plus l’état API.
Le pied de page HTML affiche la même version courte.

## Documentation API (admin)

Page Swagger UI en lecture seule : `/admin/api-docs` (rôle admin).

- La spécification OpenAPI est récupérée côté serveur (`GET /api/v1/openapi.yaml`) puis
  servie au navigateur via `/admin/api-docs/openapi.yaml` — le navigateur n’appelle pas l’API.
- Assets Swagger UI vendorisés dans le dépôt (`vendor/swagger-ui/`, `swagger-ui-dist@5.36.0`)
  puis copiés dans l’image vers `/app/vendor/swagger-ui` — aucun CDN (CSP), aucun `npm pack`
  pendant le build (le labo a timeout vers `registry.npmjs.org` depuis Docker).
- Aucun « Try it out » (`supportedSubmitMethods: []`).
