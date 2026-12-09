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

---

## Étape 1 — Décrire les données (Pydantic)

### Modèles créés

| Ressource | Modèles |
|---|---|
| Livre | `LivreCreation`, `LivreModification`, `Livre`, `LivreAvecDisponibilite` |
| Membre | `MembreCreation`, `Membre` |
| Emprunt | `Emprunt`, `RetourEmprunt` |
| Autres | `Statistiques`, `TopLivre`, `Message`, `EtatApi` |
| Listes fermées | `Categorie` et `TypeMembre` (des `Enum`) |

Toutes les règles manuelles sont dans les modèles :

| Règle d'origine | Où elle est maintenant |
|---|---|
| ISBN = 13 caractères (l. 93) | `Isbn = Annotated[str, Field(min_length=13, max_length=13)]` |
| Année pas dans le futur (l. 95, 124) | `Annee` avec un `AfterValidator` (la règle dépend de la date du jour, donc un simple `Field(le=...)` ne suffit pas) |
| Catégorie connue (l. 97, 126) | `categorie: Categorie` (Enum) |
| Au moins 1 exemplaire (l. 99, 128) | `Exemplaires = Annotated[int, Field(ge=1)]` |
| Email valide (l. 184) | `email: EmailStr` (vérification plus sérieuse que « contient @ et . ») |
| Type etudiant/enseignant (l. 186) | `type: TypeMembre` (Enum) |

Les règles `Annee`, `Isbn`, `Exemplaires` sont des **types réutilisables** : écrites une seule fois et utilisées dans la création, la modification et la sortie.

La règle « email déjà utilisé » (409) reste dans la route : ce n'est pas une règle sur la **forme** de la donnée mais sur l'**état** de la base, un modèle ne peut pas la vérifier.

### Justification : pourquoi 4 modèles pour un Livre ?

Parce que les données ne sont **pas les mêmes** selon le moment :

1. **`LivreCreation`** (entrée du `POST`) : tous les champs sont **obligatoires**, mais **pas d'`id`** — c'est le serveur qui le génère, le client ne doit pas pouvoir le choisir.
2. **`LivreModification`** (entrée du `PUT`) : tous les champs sont **optionnels** (on ne modifie que ce qu'on envoie), et **pas d'`isbn`** car l'API d'origine ne permettait pas de le modifier. Si on réutilisait `LivreCreation`, on obligerait le client à renvoyer tout le livre.
3. **`Livre`** (sortie) : les champs + l'`id`.
4. **`LivreAvecDisponibilite`** (sortie de `GET /livres` et `GET /livres/{id}`) : `Livre` + `disponibles`, un champ **calculé** qui n'est pas stocké. La recherche et le `POST` d'origine ne renvoyaient pas ce champ, donc il faut un modèle séparé pour ne pas changer les réponses.

Avec un seul modèle, on aurait soit des champs obligatoires qui gênent (id à la création), soit tout optionnel et plus aucune validation.

### Changements visibles (autorisés par la règle 1)
- Les données de création/modification sont maintenant envoyées en **corps JSON** au lieu de paramètres d'URL. Les **URL ne changent pas**. C'est l'usage normal d'un `POST`/`PUT` et c'est ce qui permet à FastAPI de valider avec un modèle.
- Les erreurs de validation passent de **400 à 422**. Justification : 422 (« Unprocessable Entity ») est le code standard de FastAPI pour des données mal formées ; avant, l'API renvoyait déjà 422 pour un mauvais type (`"trois"`) et 400 pour une mauvaise valeur, maintenant **toutes** les erreurs de validation ont le même code et le même format, avec le nom du champ fautif.
- `GET /livres/recherche?categorie=bd` renvoie 422 au lieu de `[]`, car la catégorie est maintenant une liste fermée.

**Effet de bord remarqué** : à cette étape, le corps JSON est validé **avant** que la fonction vérifie la clé admin ou l'existence du livre. Exemple : `PUT /livres/L999` avec `{"exemplaires": 0}` renvoie 422 au lieu de 404. Ce problème est corrigé à l'étape 3 (les dépendances sont exécutées avant la validation du corps).

---

## Étape 2 — Découper l'application

### Arborescence (dessinée avant de la créer)

```
biblio/                      ← racine du dépôt
├── main.py                  ← point d'entrée : crée l'app et branche les routeurs, c'est tout
├── requirements.txt
├── ANALYSE.md
└── biblio/                  ← le code de l'application
    ├── config.py            ← TOUTES les règles de la bibliothèque (durée, pénalité, limites…)
    ├── data.py              ← les données en mémoire (LIVRES, MEMBRES, EMPRUNTS)
    ├── models/              ← la FORME des données (Pydantic)
    │   ├── livre.py
    │   ├── membre.py
    │   ├── emprunt.py
    │   └── commun.py        ← Message, Statistiques…
    ├── services/            ← la logique métier réutilisable, sans HTTP
    │   ├── livres.py        ← trouver_livre, nb_exemplaires_empruntes…
    │   ├── membres.py
    │   └── emprunts.py      ← calcul du retard et de la pénalité
    └── routers/             ← les ROUTES, un fichier par ressource
        ├── racine.py        ← GET /
        ├── livres.py
        ├── membres.py
        ├── emprunts.py      ← un bug sur les emprunts ? c'est ici
        └── stats.py
```

- Un bug sur les emprunts → `routers/emprunts.py` (la route) ou `services/emprunts.py` (le calcul).
- Une règle à changer (21 jours, 4 emprunts max…) → **uniquement** `config.py`.
- `main.py` ne contient plus aucune route : il crée l'application et appelle `include_router`.
- Dans `/docs`, chaque routeur a un `tag` (livres, membres, emprunts, stats) avec une description (`openapi_tags` dans `main.py`) : les routes d'une même ressource sont regroupées.

`main.py` reste à la racine pour que la commande `uvicorn main:app --reload` du README fonctionne toujours. Le package s'appelle `biblio` (et pas `app`) pour ne pas confondre avec la variable `app` de `main.py`.

### Problème rencontré : où mettre le code partagé entre plusieurs routeurs ?

En découpant, la fonction « trouver un livre par son id » et le « comptage des exemplaires empruntés » étaient nécessaires à la fois dans `routers/livres.py` **et** dans `routers/emprunts.py` (pour emprunter, il faut vérifier que le livre existe et qu'il reste un exemplaire) et dans `routers/stats.py`.

Ma première idée était d'importer ces fonctions depuis `routers/livres.py` dans `routers/emprunts.py`. Problème : un routeur dépendrait d'un autre routeur, et dès que `livres.py` aurait besoin de quelque chose dans `emprunts.py` (ex. pour savoir si un livre est emprunté avant de le supprimer), on obtiendrait un **import circulaire** (`ImportError`).

**Solution** : créer un dossier `services/` qui contient la logique métier **sans aucune notion HTTP** (pas de `HTTPException`, pas de routes). Les routeurs importent les services, les services importent seulement `data.py` et `config.py`. Les imports vont toujours dans le même sens (routers → services → data/config), donc pas de cycle.

Deuxième point d'attention : les listes `LIVRES`, `MEMBRES`, `EMPRUNTS` sont importées dans plusieurs fichiers. Ça marche parce qu'on les modifie **sur place** (`append`, `remove`, `update`). Si un module faisait `LIVRES = [...]`, il créerait une nouvelle liste que les autres modules ne verraient pas.

---

## Étape 3 — Supprimer les répétitions avec l'injection de dépendances

Toutes les dépendances sont dans `biblio/dependencies.py`.

| Répétition (étape 0) | Dépendance créée | Routes qui l'utilisent |
|---|---|---|
| R1 – vérif clé admin (6 fois) | `verifier_cle_admin` | **au niveau du groupe** : `router_admin` des livres (`POST /livres`, `PUT` et `DELETE /livres/{idLivre}`), `router_admin` des membres (`GET /membres`, `GET /membres/{idMembre}`), routeur `stats` (`GET /stats`) |
| R2 – recherche livre + 404 (4 fois) | `livre_existant` | `GET /livres/{idLivre}`, `PUT /livres/{idLivre}`, `DELETE /livres/{idLivre}`, `POST /emprunts` |
| R3 – recherche membre connecté + 401 (3 fois) | `membre_connecte` | **au niveau du groupe** : tout le routeur `emprunts` ; et récupéré en paramètre dans `GET /emprunts/moi`, `POST /emprunts/{idEmprunt}/retour` |
| R4 – validation skip/limit (2 fois) | `pagination` (renvoie un objet `Pagination`) | `GET /livres`, `GET /membres` |
| Règles d'emprunt pénalité + limite (l. 233-244) | `membre_autorise_a_emprunter` → **utilise `membre_connecte`** | `POST /emprunts` |
| Recherche emprunt + 404 + « pas le vôtre » (l. 271-278) | `emprunt_du_membre` → **utilise `membre_connecte`** | `POST /emprunts/{idEmprunt}/retour` |
| R5 – comptage des exemplaires empruntés (4 fois) | *pas une dépendance* : fonction `services.livres.nb_exemplaires_empruntes` | `GET /livres`, `GET /livres/{idLivre}`, `DELETE /livres/{idLivre}`, `POST /emprunts` |
| R6 – validations du livre (2 fois) | *pas une dépendance* : types Pydantic `Annee`, `Isbn`, `Exemplaires`, `Categorie` (étape 1) | `POST /livres`, `PUT /livres/{idLivre}` |

**6 dépendances** au total. Pourquoi R5 n'est pas une dépendance : une dépendance sert à transformer/vérifier quelque chose qui vient **de la requête** (un paramètre). Le comptage prend un id de livre déjà vérifié et sert aussi dans des calculs (liste des livres), c'est donc une simple fonction de service.

### Points importants
- **Chaînage** : `membre_autorise_a_emprunter` et `emprunt_du_membre` reçoivent `membre = Depends(membre_connecte)`. Ils ne recherchent pas le membre eux-mêmes : FastAPI exécute d'abord `membre_connecte` (401 si inconnu) puis leur passe le membre trouvé.
- **Protection de groupe** : `APIRouter(..., dependencies=[Depends(verifier_cle_admin)])`. Toute route ajoutée dans ce routeur est protégée automatiquement : on ne peut plus « oublier de recopier le if » (problème relevé à l'étape 0, question 5). Pour les livres et les membres, il y a deux routeurs par fichier (un public, un admin) car certaines routes de la même ressource sont publiques (consultation, inscription).
- **Cache** : `membre_connecte` est utilisé à la fois par le groupe `emprunts` et par la route. FastAPI met le résultat en cache pendant la requête, la recherche n'est faite qu'une fois.
- **Un même paramètre, deux origines** : `livre_existant(idLivre: str)` lit `idLivre` dans le **chemin** pour `/livres/{idLivre}` et dans la **query string** pour `POST /emprunts?idLivre=…`. FastAPI choisit tout seul selon l'URL de la route.
- **Ordre des erreurs conservé** : dans `POST /emprunts`, je déclare `livre_existant` **avant** `membre_autorise_a_emprunter` pour garder l'ordre d'origine (404 livre introuvable avant 403 pénalité). Et comme les dépendances sont exécutées **avant** la validation du corps JSON, l'effet de bord de l'étape 1 a disparu : une mauvaise clé renvoie de nouveau 401 même si les données sont invalides, et un livre inexistant renvoie 404.
- La pagination utilise maintenant `Query(ge=0)` / `Query(ge=1, le=PAGINATION_LIMIT_MAX)` : les erreurs passent de 400 à 422, comme pour les autres validations (même justification qu'à l'étape 1).

---

## Étape 4 — Prouver que rien n'est cassé

Les scénarios ont été joués sur le code d'origine (**avant**) et sur le code final (**après**). Ils sont aussi automatisés dans `tests/test_api.py` (25 tests) :

```bash
pip install -r requirements.txt
python -m pytest -v
```

> « Avant », les données de création étaient passées en paramètres d'URL ; « après », en corps JSON (voir étape 1). Les URL sont identiques.

### Cas qui fonctionnent

| # | Requête | Avant | Après |
|---|---|---|---|
| 1 | `GET /livres?skip=0&limit=2` | 200, L001 et L002 avec `disponibles` (L001 : 2) | 200, identique |
| 2 | `POST /livres?cle=secret-biblio` avec Dune (ISBN 13 car., roman, 2 ex.) | 200, livre `L009` créé | 200, identique |
| 3 | `POST /emprunts/E002/retour?idMembre=M001` (6 jours de retard) | 200, `jours_de_retard: 6`, `penalite: 3.0` | 200, identique |
| 4 | `GET /stats?cle=secret-biblio` | 200, 3 emprunts en cours, top 1 = Clean Code (2) | 200, identique |

### Cas d'erreur

| # | Requête | Avant | Après |
|---|---|---|---|
| 5 | `POST /livres?cle=mauvaise` | 401 « Clé admin invalide » | 401, identique |
| 6 | `GET /membres` (sans `cle`) | 422 « Field required » | 422, identique |
| 7 | `GET /livres/L999` | 404 « Livre L999 introuvable » | 404, identique |
| 8 | `POST /livres` avec `exemplaires: "trois"` | 422 « valid integer » | 422, identique |
| 9 | `POST /livres` avec un ISBN de 12 caractères | 400 « L'ISBN doit faire 13 caractères » | **422** « at least 13 characters » *(changement justifié, étape 1)* |
| 10 | `POST /livres` avec `categorie: "bd"` | 400 « Catégorie inconnue » | **422** avec la liste des catégories autorisées |
| 11 | `GET /livres?limit=100` | 400 « limit doit être entre 1 et 50 » | **422** « less than or equal to 50 » |
| 12 | `POST /membres` avec `alice@univ.fr` (déjà pris) | 409 « Email déjà utilisé » | 409, identique |
| 13 | `GET /emprunts/moi?idMembre=M999` | 401 « Membre inconnu » | 401, identique |
| 14 | `POST /emprunts?idMembre=M002&idLivre=L002` (M002 a une pénalité) | 403 « Pénalité impayée » | 403, identique |
| 15 | `POST /emprunts?idMembre=M002&idLivre=L999` (pénalité + livre inexistant) | 404 (le livre est vérifié en premier) | 404, identique (ordre conservé) |
| 16 | `POST /emprunts?idMembre=M004&idLivre=L005` (1 seul ex., déjà emprunté) | 409 « Plus d'exemplaire disponible » | 409, identique |
| 17 | `POST /emprunts/E001/retour?idMembre=M003` (emprunt de M001) | 403 « Cet emprunt n'est pas le vôtre » | 403, identique |
| 18 | `DELETE /livres/L001?cle=secret-biblio` (emprunté) | 409 « Ce livre est actuellement emprunté » | 409, identique |

**Bilan** : toutes les réponses sont identiques, sauf les erreurs de **validation de format** qui passent de 400 à 422 (règle 1 du TP, justifié à l'étape 1).
