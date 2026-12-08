# 02 — Formulaires et interactions

Tous les POST métier portent un champ caché `csrf_token`. Validation côté frontend
(`validate_csrf_token`) avant tout appel API. Aucun script inline ni handler `onclick` /
`onsubmit` dans les templates (CSP `default-src 'self'` ; scripts via fichiers `static/js/`).

Les messages utilisateur apparaissent soit dans une liste `erreurs` du template, soit via
`flash` (catégories `ok` / `error`, affichées dans `base.html`).

## CSRF

- Génération : `ensure_csrf_token()` (session serveur).
- Présent sur : connexion, TOTP, déconnexion, mon-suivi, espace (mot de passe / suppression /
  TOTP), films admin (création / édition / suppression / supports), utilisateurs admin.
- Refus : HTTP 400 + message « Jeton CSRF invalide… », ou flash + redirect selon la route.

## Confirmations navigateur

Attribut HTML `data-confirm="…"` sur certains `<form>` ; `confirm.js` intercepte `submit`
et appelle `window.confirm`. Exemples : suppression de compte, suppression de film/support
(à vérifier page par page dans les templates concernés).

## Formulaires

### Connexion — POST `/connexion`

| Champ | Validation frontend | API |
|---|---|---|
| `email`, `mot_de_passe` | non vides | `POST /api/v1/auth/login` |
| `csrf_token` | obligatoire | — |

Messages : « Identifiants invalides » (401/422) ; « API indisponible… » ; générique sinon.
Si `mfa_requis` : redirect `/connexion/totp` (pas de Bearer encore).

### TOTP login — POST `/connexion/totp`

| Champ | Validation frontend | API |
|---|---|---|
| `code` | exactement 6 chiffres | `POST /api/v1/auth/totp` (`mfa_jeton` + `code`) |
| `csrf_token` | obligatoire | — |

Annulation : POST `/connexion/totp/annuler` (CSRF) efface le challenge MFA.

### Déconnexion — POST `/deconnexion`

CSRF ; tente `POST /api/v1/auth/logout` puis efface toujours la session locale.

### Mon suivi — POST `/films/<id>/mon-suivi`

| Champ | Validation frontend | Corps API |
|---|---|---|
| `vu` | case `on` → true | `{"vu": false}` si décoché |
| `note` | si vu : vide → `null` ; sinon entier 1..5 | `{"vu": true, "note": …}` |
| `csrf_token` | obligatoire | — |

Erreurs locales ou message API 422 affichés sur la fiche. JS `suivi-note.js` désactive la
note si « vu » est décoché.

### Espace — changement de mot de passe

Champs : `ancien_mot_de_passe`, `nouveau_mot_de_passe` (≥ 12 car.), `confirmation` (égalité),
CSRF. API : `POST /api/v1/moi/mot-de-passe`. Flash « Mot de passe mis à jour. » si succès.
401 → « Ancien mot de passe incorrect. » ; 422 → message API ou règle générique.

### Espace — suppression de compte

Champs : `confirmation` doit valoir `SUPPRIMER`, `mot_de_passe`, CSRF.
API : `DELETE /api/v1/moi`. 409 → dernier admin ; 401 → mot de passe incorrect.
Flash « Votre compte a été supprimé. »

### Espace — enrôlement TOTP (admin)

Actions POST `action=demarrer` ou `action=activer` (+ `code` 6 chiffres), CSRF.
API : `POST /api/v1/moi/totp/enrolement` puis `…/activation`. QR servi en data-URI base64
(pas de `|safe` HTML).

### Admin — recherche TMDB (GET)

Query `q`, optionnel `annee` (1888–3000). Pas de POST. API `GET /api/v1/tmdb/recherche`.

### Admin — film nouveau / modifier

Champs film (`forms_films.film_fields_from_form`) : `titre` (obligatoire), `annee` (1888–2100),
`realisateur`, `genres` (liste séparée par virgules), `duree_minutes` (1–600 si présent),
`synopsis`, `affiche_url` / `backdrop_url` (doivent commencer par `https://` si non vides),
`bande_annonce_youtube` (11 car. si présent), `tmdb_id` (entier ≥ 1 si présent).

À la création : support obligatoire (`type` physique|numerique, `format` selon listes
`PHYSIC_FORMATS` / `NUMERIC_FORMATS`, `emplacement` non vide) → `POST /api/v1/films` avec
`supports: […]`. Édition : `PATCH /api/v1/films/{id}` (sans supports dans ce formulaire).

Messages 422 : détail `error.message` / `error.details` de l’API uniquement (jamais
`str(exc)`).

### Admin — supports (fiche film)

Ajout / modification / suppression via POST dédiés ; validation `support_from_form`.
Suppression du dernier support : API 409 → message « Impossible de supprimer le dernier
support. ». JS `support-format.js` / `support-panel.js` gèrent formats et panneaux.

### Admin — utilisateurs

Création : `email` (contient `@`), `nom_affiche`, `mot_de_passe` (≥ 12), CSRF →
`POST /api/v1/admin/utilisateurs` (201). Pas de sélecteur de rôle (comptes user).
409 → e-mail déjà pris.

Modification : `nom_affiche`, `actif` (`true`/`false`) → PATCH. 403 à la désactivation
d’un admin → message dédié.

Reset mot de passe : `nouveau_mot_de_passe` / `confirmation` (≥ 12, égaux) →
`POST …/mot-de-passe`. Flash « Mot de passe réinitialisé (sessions révoquées). »

### Démo — `/demo/formulaire`

`titre`, `annee` (entier 1888–2100) ; pas d’API, pas de CSRF (page pédagogique publique).

## Fichiers JavaScript (`app/static/js/`)

| Fichier | Rôle |
|---|---|
| `theme-boot.js` | Avant paint : lit `localStorage` `rt0705-theme`, pose `data-theme` (évite flash). |
| `theme.js` | Bouton `#theme-toggle` : bascule clair/sombre + persistance. |
| `confirm.js` | Confirmations via `data-confirm` sur submit. |
| `suivi-note.js` | Active/désactive le champ note selon la case « vu ». |
| `support-format.js` | Filtre les options de format selon le type de support. |
| `support-panel.js` | Ouvre/ferme les panneaux d’édition de supports. |
| `swagger-init.js` | Initialise SwaggerUIBundle (URL depuis `data-spec-url`, lecture seule). |

Chargement : `theme-boot.js` dans `<head>` ; `theme.js` / `confirm.js` en fin de
`base.html` ; les autres via `{% block scripts %}` des pages concernées. Aucun CDN.
