# Drill Note (MUE401) — Carte de progression

Application web statique (HTML / CSS / JavaScript) pour suivre l'avancement
d'un groupe d'étudiants sur un parcours pédagogique en serpentin.
Conçu pour le cours **MUE 401** — T. Pilote / A. Cayer.

> Cette version est une conversion du code Flask (`app.py`) en site
> **100 % statique**, prêt à être déposé sur GitHub et publié via
> **GitHub Pages** (ou tout autre hébergeur de fichiers statiques).

---

## Pages

| Fichier            | Rôle                                                                  |
| ------------------ | --------------------------------------------------------------------- |
| `index.html`       | Carte de progression : route en serpentin, bornes et avatars.         |
| `overview.html`    | Vue d'ensemble des étudiants avec pastilles, légende et tri.          |
| `settings.html`    | Réglages administrateur (participants, bornes, liens, ressources).    |
| `app.css`          | Feuille de style commune aux trois pages.                             |
| `app.js`           | Logique client (état, rendu, persistance, login admin).               |

---

## Lancer en local

Aucune installation requise. Deux options :

### Option A — double-clic

Ouvrez directement `index.html` dans votre navigateur.
*Limitation :* certains navigateurs bloquent `localStorage` quand on charge un
fichier via `file://`. Si la persistance ne fonctionne pas, utilisez l'option B.

### Option B — petit serveur local (recommandé)

Depuis le dossier `site/` :

```bash
python3 -m http.server 5050
```

Puis ouvrez : <http://127.0.0.1:5050/>

Pour ouvrir directement sur un avatar précis :
<http://127.0.0.1:5050/?student=s1>

---

## Publication sur GitHub Pages

1. Créez un nouveau dépôt sur GitHub (par exemple `drill-note-mue401`).
2. Déposez le contenu du dossier `site/` à la racine du dépôt :
   ```bash
   git init
   git add .
   git commit -m "Drill Note (MUE401) - version statique"
   git branch -M main
   git remote add origin https://github.com/VOTRE-COMPTE/drill-note-mue401.git
   git push -u origin main
   ```
3. Sur GitHub : **Settings → Pages → Source : `main` / `(root)`**.
4. Patientez ~1 minute. Votre site sera disponible à :
   `https://VOTRE-COMPTE.github.io/drill-note-mue401/`

> Les liens personnels des étudiants (bouton « Copier ») sont générés
> automatiquement à partir de l'URL courante : ils fonctionnent aussi bien en
> local que sur GitHub Pages.

---

## Réglages administrateur

La page `settings.html` est protégée par un mot de passe.

- **Mot de passe par défaut :** `admin`
- Modifiable dans `app.js` (constante `ADMIN_PASSWORD` en tête du fichier).

> **Important :** la vérification est **côté client** (JavaScript). Cette
> protection est seulement un garde-fou visuel : elle empêche les accès
> accidentels, mais n'est **pas** une sécurité réelle. Quiconque sait
> consulter le code source du site peut lire le mot de passe.
> Si vous avez besoin d'une vraie authentification, conservez la version
> Flask `app.py` derrière un serveur.

---

## Persistance des données

Toutes les données (étudiants, bornes, liens, couleurs, avancement) sont
sauvegardées **automatiquement** dans le `localStorage` du navigateur.

- Chaque navigateur / appareil possède sa propre copie ; il n'y a pas de
  synchronisation entre appareils.
- Les onglets d'un même navigateur se synchronisent en direct.
- Pour réinitialiser les données : page **Réglages → bouton « Réinitialiser »**
  (ou videz le `localStorage` du site dans les outils développeur).

---

## Structure des données

`localStorage` clé `drillnote_mue401_v1` :

```json
{
  "students": [
    { "id": "s1", "name": "Étudiant 1", "avatar": "😀", "color": "#ff3b30", "level": 0 }
  ],
  "bornes": [
    { "id": "b1", "name": "Borne 1", "color": "#ffffff", "link": "" }
  ],
  "resources": [
    { "name": "Ressources", "link": "", "priority": true }
  ]
}
```

---

## Licence

Choisissez la licence qui vous convient (par exemple MIT) et ajoutez un
fichier `LICENSE` à la racine du dépôt.
