# 01 — Pages et parcours

Document dérivé du code actuel (`app/`, `app/templates/`). Le navigateur ne parle qu’au
frontend ; les appels API listés sont effectués **côté serveur** via `api_client`.

Légende accès : **A** = anonyme, **U** = authentifié (`login_required`), **Ad** = admin
(`admin_required`). Un user non admin reçoit 403 HTML ; un anonyme est redirigé vers
`/connexion` (sauf pages publiques).

## Catalogue des routes

| Méthode | URL | Accès | Appels API | Template |
|---|---|---|---|---|
| GET | `/` | A/U | — | redirect → `/films` si session, sinon `/connexion` |
| GET | `/health` | A | `GET /health` (sans Bearer) | JSON (pas de template) |
| GET | `/statut` | Ad | `GET /health` | `index.html` |
| GET/POST | `/connexion` | A | POST : `POST /api/v1/auth/login` | `auth/connexion.html` |
| GET/POST | `/connexion/totp` | A (challenge MFA) | POST : `POST /api/v1/auth/totp` | `auth/totp.html` |
| POST | `/connexion/totp/annuler` | A (challenge MFA) | — | redirect `/connexion` |
| POST | `/deconnexion` | U | `POST /api/v1/auth/logout` (204 ; session locale effacée même si échec) | redirect `/connexion` |
| GET | `/films` | U | `GET /api/v1/films` (+ query `q`, `genre`, `vu`, `sort`, `page`, `limit`) | `films/liste.html` |
| GET | `/films/<id>` | U | `GET /api/v1/films/{id}` | `films/detail.html` |
| POST | `/films/<id>/mon-suivi` | U | `PATCH /api/v1/films/{id}/mon-suivi` | redirect fiche ou `films/detail.html` (erreurs) |
| GET | `/espace` | U | onglets `vus`/`notes` : `GET /api/v1/moi/suivis` ; `stats` : `GET /api/v1/moi/statistiques` ; `compte` : — | `espace/index.html` |
| POST | `/espace/mot-de-passe` | U | `POST /api/v1/moi/mot-de-passe` (204) | `espace/index.html` ou redirect |
| GET | `/espace/export` | U | `GET /api/v1/moi/export` | fichier JSON (`rt0705-export-rgpd.json`) |
| POST | `/espace/supprimer` | U | `DELETE /api/v1/moi` (204) | redirect `/connexion` ou `espace/index.html` |
| GET/POST | `/espace/totp` | Ad | `POST /api/v1/moi/totp/enrolement` ; `POST /api/v1/moi/totp/activation` | `espace/totp.html` |
| GET | `/admin` | Ad | `GET /api/v1/admin/statistiques` | `admin/dashboard.html` |
| GET | `/admin/export/films` | Ad | `GET /api/v1/admin/export/films` | fichier JSON catalogue |
| GET | `/admin/journal` | Ad | `GET /api/v1/admin/journal` (`page`, `evenement`) | `admin/journal.html` |
| GET | `/admin/films/tmdb` | Ad | si `q` : `GET /api/v1/tmdb/recherche` | `admin/tmdb_recherche.html` |
| GET/POST | `/admin/films/nouveau` | Ad | GET `tmdb_id` : `GET /api/v1/tmdb/films/{id}` ; POST : `POST /api/v1/films` (201) | `admin/film_form.html` |
| GET/POST | `/admin/films/<id>/modifier` | Ad | `GET` + `PATCH /api/v1/films/{id}` | `admin/film_form.html` |
| POST | `/admin/films/<id>/supprimer` | Ad | `DELETE /api/v1/films/{id}` | redirect `/films` |
| POST | `/admin/films/<id>/supports` | Ad | `POST /api/v1/films/{id}/supports` (201) | redirect fiche ou `films/detail.html` |
| POST | `/admin/films/<id>/supports/<sid>/modifier` | Ad | `PATCH /api/v1/films/{id}/supports/{sid}` | idem |
| POST | `/admin/films/<id>/supports/<sid>/supprimer` | Ad | `DELETE /api/v1/films/{id}/supports/{sid}` | idem |
| GET | `/admin/utilisateurs` | Ad | `GET /api/v1/admin/utilisateurs` | `admin/utilisateurs.html` |
| GET/POST | `/admin/utilisateurs/nouveau` | Ad | POST : `POST /api/v1/admin/utilisateurs` (201) | `admin/utilisateur_form.html` |
| POST | `/admin/utilisateurs/<id>/modifier` | Ad | `PATCH /api/v1/admin/utilisateurs/{id}` | redirect liste |
| POST | `/admin/utilisateurs/<id>/mot-de-passe` | Ad | `POST /api/v1/admin/utilisateurs/{id}/mot-de-passe` (204) | liste / erreurs |
| GET | `/admin/api-docs` | Ad | — (assets/spec via routes ci-dessous) | `admin/api_docs.html` |
| GET | `/admin/api-docs/openapi.yaml` | Ad | `GET /api/v1/openapi.yaml` (`get_text`) | YAML (`application/yaml`) |
| GET | `/admin/api-docs/assets/<name>` | Ad | — | fichiers vendor (`swagger-ui-bundle.js`, `swagger-ui.css` uniquement) |
| GET | `/mentions-legales` | A | — | `legal/mentions.html` |
| GET | `/confidentialite` | A | — | `legal/confidentialite.html` |
| GET | `/demo/page-simple` | A | — | `demo/page_simple.html` |
| GET/POST | `/demo/formulaire` | A | — (local) | `demo/formulaire.html` / `demo/formulaire_resultat.html` |
| GET | `/demo/films-json` | A | — (lit `app/data/films_demo.json`) | `demo/films_json.html` |

## Navigation visible (`base.html`)

- Authentifié : Films, Mon espace, Déconnexion ; admin en plus : Admin, Journal, Nouveau film, Utilisateurs.
- Liens secondaires : Statut (`/statut`, **route admin**).
- Pied de page : Mentions légales, Confidentialité, attribution TMDB, `version` (7 car. de `GIT_SHA`).
- Démos sujet : URLs directes `/demo/page-simple`, `/demo/formulaire`, `/demo/films-json` (pas d’index `/demo/`, pas de lien nav/footer).

Les menus ne constituent **pas** une autorisation : chaque route sensible est décorée
`login_required` / `admin_required`, et l’API recontrôle le Bearer.

## Parcours utilisateur (étapes)

1. Ouvrir `/connexion` ; saisir email / mot de passe (CSRF).
2. Le frontend appelle `POST /api/v1/auth/login`. Sans MFA : session + redirect `/films`.
   Avec `mfa_requis` : redirect `/connexion/totp` (jeton MFA en session serveur).
3. Parcourir `/films` (filtres, pagination) puis une fiche `/films/<id>`.
4. Sur la fiche : cocher « vu », optionnellement noter 1–5 ; POST `/films/<id>/mon-suivi`
   → `PATCH …/mon-suivi`.
5. Ouvrir `/espace` : onglets vus / notes / stats / compte.
6. Export RGPD : GET `/espace/export` → JSON téléchargé.
7. Suppression du compte : POST `/espace/supprimer` (confirmation `SUPPRIMER` + mot de passe)
   → `DELETE /api/v1/moi` → déconnexion → `/connexion`.

## Parcours admin (étapes)

1. Connexion admin ; si TOTP actif : `/connexion/totp` avec code à 6 chiffres.
2. Tableau de bord `/admin` (statistiques + barres CSS ; export catalogue JSON).
3. Ajout de film via TMDB : `/admin/films/tmdb` → « Utiliser » → `/admin/films/nouveau?tmdb_id=`
   (préremplissage) → POST création avec au moins un support → fiche film.
4. Gestion des comptes : `/admin/utilisateurs` (créer, modifier nom/actif, reset mot de passe).
5. Journal d’audit : `/admin/journal` (filtre `evenement`, pagination) ;
   l’IP navigateur est transmise à l’API via `X-Forwarded-For`.
6. Documentation API lecture seule : `/admin/api-docs` (Swagger UI ; spec proxyfiée ;
   pas de « Try it out »).
7. Enrôlement TOTP admin (optionnel) : `/espace/totp` (QR data-URI, activation).

## Démos pédagogiques (sujet)

Accessibles sans authentification sous le préfixe `/demo` (pas de page d’index) :

1. `/demo/page-simple` — page HTML Jinja2 minimale.
2. `/demo/formulaire` — formulaire titre/année validé en Python (sans API).
3. `/demo/films-json` — rendu depuis `app/data/films_demo.json`.
