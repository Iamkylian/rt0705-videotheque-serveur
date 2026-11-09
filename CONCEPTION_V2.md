# RT0705 — Serveur de présentation Flask/Jinja2 V2

Cette V2 adopte un **catalogue partagé** avec deux rôles : `admin` gère films,
supports et comptes utilisateurs ; `user` consulte et gère uniquement son suivi
personnel (`vu`, `note`). Les administrateurs disposent également d'un suivi personnel.

## Documents
- [`docs/01_pages_parcours.md`](docs/01_pages_parcours.md) : pages et rôles.
- [`docs/02_formulaires_et_interactions.md`](docs/02_formulaires_et_interactions.md) : formulaires, sessions et appels REST.
- [`docs/03_tests_ui.md`](docs/03_tests_ui.md) : scénarios utilisateurs et tests.
- [`docs/04_architecture_frontend.md`](docs/04_architecture_frontend.md) : architecture et sécurité.

La référence API est définie dans le dépôt `rt0705-videotheque-api/docs/openapi.yaml`.
Ces fichiers sont **de la documentation**, pas encore du code Flask à exécuter.
