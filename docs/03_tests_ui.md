# 03 — Tests frontend, scénarios E2E et acceptation

| ID | Parcours | Résultat attendu |
|---|---|---|
| UI01 | Visiteur ouvre `/films` | Redirection vers `/connexion` |
| UI02 | Mauvais identifiants | Erreur générique sans exposition de secrets |
| UI03 | User ouvre catalogue | Films visibles, aucun bouton de modification admin |
| UI04 | Admin ouvre catalogue | Actions de gestion disponibles |
| UI05 | User modifie formulaire HTML d'ajout Film | 403, API n'autorise pas la création |
| UI06 | User A note un film | Sa note apparaît sur sa fiche |
| UI07 | User B ouvre le même film | Note de B indépendante de A |
| UI08 | User A passe `vu=false` | Affichage note vide |
| UI09 | Admin crée film/support puis corrige fiche | Catalogue actualisé et redirection 303 |
| UI10 | Admin crée compte, le désactive | Ce compte ne peut plus accéder à l'API |
| UI11 | Formulaire POST sans CSRF | Refus, pas d'effet |
| UI12 | Logout | Session effacée, jeton API révoqué |
| UI13 | Session expirée | Redirection login, pas de boucle |
| UI14 | API indisponible | Page 503 contrôlée |
| UI15 | Filtres/recherche/pagination | Préservation des filtres et tri cohérent |

Tester avec **trois identités différentes** dans des navigateurs ou sessions privées :
1 admin et 2 users. Un formulaire caché n'est pas une sécurité ;
appeler directement l'API doit aussi renvoyer 403 aux comptes non autorisés.
