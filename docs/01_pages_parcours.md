# 01 — Pages et parcours utilisateur

## Parcours standard
Visiteur → `/connexion` → validation des identifiants par API → session frontend → `/films`.
Si l'API renvoie `401` (expiration), la session frontend est détruite et
l'utilisateur est redirigé vers la connexion, avec message explicite.

## Pages Flask/Jinja2
| Méthode | Route web | Qui | Rôle / API |
|---|---|---|---|
| GET/POST | `/connexion` | Anonyme | Connexion : `POST /api/v1/auth/login` |
| POST | `/deconnexion` | Authentifié | `POST /api/v1/auth/logout`, puis suppression session |
| GET | `/` | Authentifié | Tableau de bord (optionnel) |
| GET | `/films` | Authentifié | Catalogue + recherche, GET `/api/v1/films` |
| GET | `/films/<id>` | Authentifié | Fiche et `mon_suivi` |
| POST | `/films/<id>/mon-suivi` | Authentifié | PATCH `/api/v1/films/{id}/mon-suivi` |
| GET/POST | `/admin/films/nouveau` | Admin | POST `/api/v1/films` |
| GET/POST | `/admin/films/<id>/modifier` | Admin | GET / PATCH Film |
| POST | `/admin/films/<id>/supprimer` | Admin | DELETE Film |
| POST | `/admin/films/<id>/supports` | Admin | POST Support |
| POST | `/admin/films/<id>/supports/<sid>/modifier` | Admin | PATCH Support |
| POST | `/admin/films/<id>/supports/<sid>/supprimer` | Admin | DELETE Support |
| GET | `/admin/utilisateurs` | Admin | GET liste comptes |
| GET/POST | `/admin/utilisateurs/nouveau` | Admin | POST création compte user |
| POST | `/admin/utilisateurs/<id>/modifier` | Admin | PATCH nom / actif |

**Les formulaires HTML écrivent en POST vers le frontend**, qui transmet
les `POST`, `PATCH` ou `DELETE` appropriés à l'API distante.

## Navigation visible
- Tous les comptes : menu Films, recherche, filtres, profil, déconnexion.
- Admin : en plus menu Administration, nouveau film, modifier/supprimer,
  gestion supports, gestion des utilisateurs.
- Les menus conditionnels ne constituent **pas** une autorisation : l'API
  recontrôle chaque requête, même si le formulaire est construit à la main.

## Écrans de démonstration
1. Se connecter en admin, ajouter un film et un support ; visible dans le catalogue.
2. Se connecter en user A, consulter le film, indiquer vu et noter 5.
3. Se connecter en user B, vérifier que le suivi est vide indépendamment de A.
4. Tenter POST Film depuis le compte user → accès refusé (403).
