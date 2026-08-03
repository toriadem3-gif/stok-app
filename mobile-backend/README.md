# Makhzani Sync API

Petit serveur (FastAPI) qui permet à l'application mobile Makhzani de
consulter les données du magasin à distance.

**Comment ça marche** : l'ordinateur du magasin reste hors-ligne pour tout
le travail quotidien (aucun changement). Quand il a une connexion internet
(même occasionnelle), il envoie une copie de ses données à ce serveur
(`POST /api/sync`). Le téléphone lit cette dernière copie synchronisée
(`GET /api/...`) — il n'y a pas de modification à distance dans cette
première version, uniquement de la consultation.

Chaque magasin est identifié par sa propre **clé API** (générée une fois
dans Paramètres du logiciel bureau, à saisir une fois dans l'app mobile).
Pas de compte utilisateur/mot de passe séparé — pensé pour un seul
propriétaire qui consulte son propre magasin.

## Lancer en local (test)

```bash
cd mobile-backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

## Déployer en ligne (gratuit ou très peu cher)

Deux options simples, gratuites pour ce niveau d'utilisation :

### Option A — Render.com
1. Créez un compte sur render.com, "New Web Service"
2. Connectez ce dossier `mobile-backend` (via GitHub, ou upload direct)
3. Render détecte `Procfile` automatiquement — build command:
   `pip install -r requirements.txt`
4. Une fois déployé, vous obtenez une URL du genre
   `https://makhzani-sync.onrender.com` — c'est cette URL que vous entrez
   dans l'app mobile et dans le logiciel bureau (Paramètres > Synchronisation)

### Option B — Railway.app
1. Créez un compte sur railway.app, "New Project" > "Deploy from folder"
2. Pointez sur `mobile-backend`
3. Railway lit `Procfile` automatiquement
4. Récupérez l'URL générée

⚠️ Sur le tier gratuit de ces plateformes, le stockage peut être remis à
zéro en cas de redéploiement — pour un usage sérieux à long terme,
prévoyez un petit tier payant (souvent < 5$/mois) avec disque persistant.

## Sécurité

La clé API n'est pas un mot de passe fort — c'est un identifiant simple
pour séparer les données de chaque magasin sur un même serveur partagé.
Ne la partagez qu'avec les personnes de confiance du magasin.
