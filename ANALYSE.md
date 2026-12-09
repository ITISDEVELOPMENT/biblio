# ANALYSE – Refactoring de BiblioAPI

> Les numéros de lignes des étapes 0 se rapportent au `main.py` **d'origine** (commit `762b093`).

---

## Étape 0 — Observer avant de toucher

### 1. Ressources manipulées et routes associées

| Ressource | Routes |
|---|---|
| **Livre** | `GET /livres` · `GET /livres/recherche` · `GET /livres/{idLivre}` · `POST /livres` · `PUT /livres/{idLivre}` · `DELETE /livres/{idLivre}` |
| **Membre** | `GET /membres` · `GET /membres/{idMembre}` · `POST /membres` |
| **Emprunt** | `GET /emprunts/moi` · `POST /emprunts` · `POST /emprunts/{idEmprunt}/retour` |
| *(Statistiques — pas une vraie ressource, c'est un calcul sur les 3 autres)* | `GET /stats` |
| *(Test de vie)* | `GET /` |

Les trois ressources sont liées : un **emprunt** relie un **membre** à un **livre**. C'est pour ça que la route `POST /emprunts` doit vérifier à la fois le membre et le livre.

### 2. Morceaux de code répétés

| # | Répétition | Lignes |
|---|---|---|
| R1 | Vérification de la clé admin `if cle != CLE_ADMIN: raise 401` | 91-92, 116-117, 145-146, 163-164, 174-175, 295-296 (**6 fois**) |
| R2 | Recherche d'un livre par son id + erreur 404 « Livre … introuvable » | 79-86, 118-123, 147-152, 227-232 (4 fois, et une boucle similaire en 306-308) |
| R3 | Recherche du membre connecté (`idMembre`) + erreur 401 « Membre inconnu » | 206-211, 221-226, 265-270 (3 fois) |
| R4 | Validation de la pagination `skip` / `limit` | 49-52, 165-168 |
| R5 | Comptage des exemplaires d'un livre actuellement empruntés (`date_retour is None`) | 55-58, 81-84, 153-155, 245-248 |
| R6 | Validation des champs d'un livre (année, catégorie, exemplaires) avec la liste des catégories recopiée | 95-100 et 124-129 (liste des catégories : 97 et 126) |

### 3. Validation des données

La validation est faite **à la main, au début de chaque route**, avec des `if … raise HTTPException(400)` (lignes 93-100, 124-129, 184-187).

Problèmes :
- **Duplication** : les mêmes règles sont recopiées dans `POST` et `PUT /livres`. Si on change une règle à un endroit, on risque d'oublier l'autre.
- **Incohérence des erreurs** : certaines erreurs renvoient `400` (vérif manuelle), d'autres `422` (vérif automatique de FastAPI sur les paramètres typés `int`). Le client reçoit deux formats d'erreur différents.
- **Rien n'est documenté** : `/docs` affiche `titre`, `isbn`, `categorie`… comme de simples chaînes, sans dire qu'un ISBN fait 13 caractères ou quelles catégories existent.
- **Validation trop faible** : l'email est seulement testé avec `"@" in email and "." in email` ; dans `/livres/recherche`, `categorie` n'est pas vérifiée du tout (une catégorie inconnue renvoie juste `[]`).
- **Pas de modèle de sortie** : on renvoie des dictionnaires, donc rien ne garantit la forme de la réponse.
- Les données sont envoyées en **paramètres d'URL** (query string), même pour créer un livre, alors qu'un `POST` devrait recevoir un corps JSON.

**`"exemplaires": "trois"`** : `exemplaires` est déclaré `int` dans la signature (ligne 90), donc c'est FastAPI qui refuse la requête **avant** d'entrer dans la fonction : réponse **422** « Input should be a valid integer ». Le `if exemplaires < 1` (ligne 99) n'est jamais atteint. On a donc deux mécanismes de validation qui cohabitent : 422 automatique pour le type, 400 manuel pour la valeur.

### 4. Valeurs écrites en dur (règles de la bibliothèque)

| Valeur | Signification | Lignes |
|---|---|---|
| `"secret-biblio"` | clé administrateur | 6 |
| `14` | durée d'un emprunt (jours) | 256 |
| `0.5` | pénalité par jour de retard (€) | 285 |
| `3` / `5` | nb max d'emprunts étudiant / enseignant | 240, 242 |
| `"etudiant"` | type de membre utilisé pour choisir la limite | 239 |
| `13` | longueur d'un ISBN | 93 |
| `1` | nb minimum d'exemplaires | 99, 128 |
| `["roman", "informatique", "histoire", "sciences"]` | catégories autorisées | 97, 126 |
| `["etudiant", "enseignant"]` | types de membre | 186 |
| `10`, `1`, `50` | pagination : limite par défaut, min, max | 48, 51, 162, 167 |
| `5` | taille du top des livres | 303 |

**Passer à 21 jours** : il faut trouver et modifier le `14` de la ligne 256. Rien ne dit que ce `14` est « la durée d'emprunt », il faut lire tout le code pour le trouver. En plus, les données de démonstration (lignes 32-36) ont été calculées pour 14 jours (ex. `-3` et `+11`), elles ne seraient plus cohérentes. Après refactoring, il suffira de changer `DUREE_EMPRUNT_JOURS` dans **un seul fichier**.

### 5. Routes protégées

- **Admin** (paramètre `cle`) : `POST /livres`, `PUT /livres/{idLivre}`, `DELETE /livres/{idLivre}`, `GET /membres`, `GET /membres/{idMembre}`, `GET /stats`.
- **Membre connecté** (paramètre `idMembre`) : les 3 routes `/emprunts`.
- Publiques : `GET /`, la consultation/recherche de livres, `POST /membres` (inscription).

La protection est un **`if` copié-collé** au début de chaque route (R1 et R3). Si on oublie de le recopier dans une nouvelle route, **la route est accessible à tout le monde, sans aucune erreur ni avertissement** : on ne s'en rend compte que si quelqu'un l'exploite. La sécurité dépend de la mémoire du développeur.

### Remarques supplémentaires
- Les id sont générés avec `len(LISTE) + 1` (lignes 102, 192, 252) : après une suppression, on peut créer deux livres avec le même id. **Je ne l'ai pas corrigé** car la règle 1 interdit de changer le comportement, mais c'est un bug à signaler.
- La clé admin passe dans l'URL : elle apparaît dans les logs et l'historique du navigateur (un en-tête HTTP serait plus sûr), mais changer ça modifierait l'utilisation de l'API.
