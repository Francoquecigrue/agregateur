# Agrégateur d'actualités personnel

Lit les flux RSS de La Libre, Le Soir et la RTBF, les stocke sur ta machine (SQLite) et les affiche dans une page simple, sans publicité ni service externe. Le résumé affiché est celui que le média publie dans son flux. Les articles payants gardent leur résumé, avec un badge « payant » et un lien vers le site du média ; la case « Masquer le payant » les retire.

## Installation (une fois)

Il faut Python 3.10 ou plus récent.

```bash
cd agregateur
python3 -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

## 1. Tester les flux (surtout Le Soir)

```bash
python check_feeds.py "Le Soir"   # ou sans argument pour tous les flux
```

Sans ordinateur : onglet *Actions → Diagnostic des flux → Run workflow* sur GitHub. Le diagnostic se lance aussi tout seul quand `feeds.py` change.

Pour chaque flux, le script affiche l'état, le nombre d'articles, la date du plus récent et la répartition gratuit / payant. Il liste aussi les balises et catégories inhabituelles : c'est là qu'on verra si Le Soir signale ses articles payants. Copie-moi la sortie et j'adapterai la détection.

## 2. Lancer l'application

```bash
python app.py
```

Puis ouvre http://127.0.0.1:5000. La première collecte prend quelques secondes ; recharge la page. Les flux sont relus toutes les 30 minutes tant que l'app tourne (bouton « Rafraîchir » pour forcer). L'app n'écoute que sur ta machine.

## Fichiers

| Fichier | Rôle |
|---|---|
| `feeds.py` | Liste des flux suivis, à modifier librement |
| `collecte.py` | Lecture des flux et stockage dans `articles.db` (`python collecte.py` pour une collecte manuelle) |
| `app.py`, `templates/`, `static/` | Interface web |
| `check_feeds.py` | Diagnostic des flux |

Les articles de plus de 30 jours sont effacés automatiquement. Pour repartir de zéro, supprime `articles.db`.

## Version en ligne sur GitHub Pages (actuelle)

Le workflow `.github/workflows/pages.yml` régénère la page toutes les 30 minutes et la publie sur https://francoquecigrue.github.io/agregateur/ . Le dépôt et le site sont publics : n'importe qui ayant l'adresse peut voir la liste des titres. La page est exclue des moteurs de recherche (`noindex`). Les articles lus et les filtres restent mémorisés sur le téléphone uniquement.

GitHub suspend les tâches planifiées d'un dépôt public après 60 jours sans commit : il suffit alors de cliquer *Enable workflow* dans l'onglet Actions.

## Version en ligne privée (Cloudflare, plus tard)

`build_site.py` génère une page autonome dans `public/`, optimisée pour mobile. Le workflow `.github/workflows/publier.yml` la régénère toutes les 30 minutes sur GitHub et la publie sur Cloudflare Pages. Les filtres et les articles lus sont mémorisés sur le téléphone. Ajoute la page à l'écran d'accueil pour l'ouvrir comme une app.

Mise en place (environ 20 minutes, une seule fois) :

1. **GitHub** : crée un dépôt **privé** et envoie-y ce dossier (avec le dossier caché `.github`).
2. **Cloudflare** : crée un compte gratuit sur cloudflare.com.
   - Note ton *Account ID* (visible dans le tableau de bord).
   - Crée un jeton d'API (*My Profile → API Tokens → Create Token*), avec la permission *Account → Cloudflare Pages → Edit*.
   - Le projet Pages `actualites` est créé automatiquement au premier lancement.
3. **Secrets GitHub** : dans le dépôt, *Settings → Secrets and variables → Actions*, ajoute `CLOUDFLARE_API_TOKEN` et `CLOUDFLARE_ACCOUNT_ID`.
4. **Lancement** : onglet *Actions → Publier le site → Run workflow*. Le journal indique les flux en erreur.
5. **Rendre le site privé** : dans Cloudflare, *Zero Trust → Access → Applications*, ajoute une application *Self-hosted* pour `actualites.pages.dev` (et `*.actualites.pages.dev`), avec une règle *Allow* limitée à ton adresse e-mail. Tu recevras un code par e-mail à la première connexion sur le téléphone. Le plan Zero Trust gratuit suffit.

Notes :
- La collecte tourne sur les serveurs de GitHub (aux États-Unis). Si un média les bloque, ses flux apparaîtront « en erreur ».
- La page contient seulement les articles présents dans les flux au moment de la collecte, soit en général un à trois jours d'actualité.
- Toutes les 30 minutes, cela fait environ 1 500 minutes d'Actions par mois, sous la limite gratuite de 2 000 minutes pour un dépôt privé. Pour économiser, passe le `cron` à `0 * * * *` (toutes les heures).
