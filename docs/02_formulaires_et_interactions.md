# 02 — Formulaires et contrats de données

## Connexion : POST `/connexion`
Champs : `email`, `mot_de_passe`, champ CSRF.
Le frontend appelle `POST /api/v1/auth/login` avec JSON, puis stocke le jeton
opaque côté **serveur** dans la session, avec rôle et identité publique.
Le navigateur ne voit que le cookie de session frontend, jamais le jeton API.
Erreur 401 : « Identifiants invalides » sans divulgation du compte.

## Formulaires admin
- Nouveau film : `titre`, `annee`, `realisateur`, `genres`, `duree_minutes`,
  `synopsis`, `affiche_url`, un premier support (`type`, `format`, `emplacement`).
- Modifier Film : propriétés métier uniquement ; les champs techniques et
  le suivi personnel ne figurent pas dans le corps `FilmPatch`.
- Gestion des supports : ajouter/modifier/supprimer ; retirer le dernier = 409.
- Création compte : `email`, `nom_affiche`, `mot_de_passe` ; aucun sélecteur
  de rôle (API crée exclusivement des utilisateurs classiques).
- Désactivation : `actif=false` ; opération administrative confirmée.

## Formulaire de suivi (user et admin)
Champs `vu` (case à cocher), `note` (sélecteur 1..5, ou vide), CSRF.
Après conversion contrôlée, transmettre à PATCH `/films/{id}/mon-suivi` :
```json
{"vu":true,"note":4}
```
Pour une case décochée :
```json
{"vu":false}
```
La note devient null et le formulaire d'un utilisateur ne doit jamais
inclure l'identifiant d'un autre compte.

## Affichage des réponses et erreurs
- Liste `GET /films` affiche `mon_suivi` **de la session courante**.
- `401` → effacer la session locale, rediriger vers `/connexion`.
- `403` → page accès refusé, statut HTTP 403.
- `404` → page film inexistant.
- `409`, `422` → afficher les erreurs métiers près des champs.
- `503` → page d'indisponibilité sans stack trace.
- À la réussite d'un POST formulaire, utiliser la séquence POST-Redirect-GET (303).
- Chaque formulaire de modification et logout vérifie un jeton CSRF.
