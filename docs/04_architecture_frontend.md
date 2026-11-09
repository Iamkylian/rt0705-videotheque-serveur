# 04 — Architecture Flask/Jinja2 et sécurité frontend

## Découpage proposé
```text
app/
  __init__.py              # fabrique Flask
  routes/
    auth.py               # login/logout
    films.py              # catalogue et mon-suivi
    admin_films.py        # administration des films et supports
    admin_utilisateurs.py # comptes users
  services/
    api_client.py         # HTTP vers le backend, délais et erreurs contrôlées
  templates/
    base.html
    auth/connexion.html
    films/liste.html
    films/detail.html
    films/formulaire.html
    admin/utilisateurs.html
  static/
    css/
```

## Sessions et jetons
- Session de navigateur tenue côté frontend (exemple Flask-Session avec
  stockage serveur local adapté au laboratoire). Le cookie n'est qu'un ID
  de session, configuré `HttpOnly`, `SameSite=Lax`, `Secure` sous HTTPS.
- Le frontend garde le jeton opaque transmis par l'API **côté serveur** et
  l'attache aux appels API avec `Authorization: Bearer ...`.
- Le frontend n'entrepose aucun hash de mot de passe ; les secrets ne sont
  jamais inclus dans le HTML/Jinja ni dans un fichier Git.
- Déconnexion POST + CSRF, appelle logout API pour révoquer le jeton,
  et efface la session frontend, même si le backend est indisponible.
- L'API doit vérifier le rôle sur chaque opération (ne pas faire confiance
  au rôle stocké dans la session frontend comme unique autorisation).

## Réseau et configuration
- `API_BASE_URL` par environnement : endpoint backend sur `10.11.14.76:5000`
  après validation du filtrage réseau.
- VM frontend `10.11.14.77`, port d'accès navigateur proposé : 8080.
- Ne pas publier MongoDB ; ne jamais appeler API directement depuis JS navigateur.
- L'usage HTTP sur VPN **n'est pas une garantie de confidentialité complète**.
  Pour un déploiement réel, ajouter HTTPS devant le frontend et TLS entre les VM.

## Démarrage pédagogique obligatoire dans le TP
Avant les pages définitives, tester la page HTML simple, le formulaire Jinja2,
puis une page qui affiche des données JSON. Prévoir le volume de code partagé
hôte↔conteneur demandé par le sujet et le déploiement coordonné des deux Flask.
