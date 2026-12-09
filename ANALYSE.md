# ANALYSE.md - Refactoring de BiblioAPI

## Étape 0 - Observer avant de toucher

### 1. Ressources et routes

| Ressource | Routes | Lignes |
|---|---|---|
| **Livres** | `GET /livres`, `GET /livres/recherche`, `GET /livres/{idLivre}`, `POST /livres`, `PUT /livres/{idLivre}`, `DELETE /livres/{idLivre}` | 47-157 |
| **Membres** | `GET /membres`, `GET /membres/{idMembre}`, `POST /membres` | 161-200 |
| **Emprunts** | `GET /emprunts/moi`, `POST /emprunts`, `POST /emprunts/{idEmprunt}/retour` | 204-289 |
| **Statistiques** (transverse, lit les 3 listes) | `GET /stats` | 293-326 |
| Santé (hors ressource) | `GET /` | 41-43 |

### 2. Morceaux de code répétés

1. **Garde admin** `if cle != CLE_ADMIN → raise 401` : lignes 91-92, 116-117, 145-146, 163-164, 174-175, 295-296 - **6 occurrences identiques**.
2. **Recherche d'un élément par `id` dans une liste + 404** : livre 79-85, 118-123, 147-152 ; membre 176-179, 206-211, 221-226, 265-270 ; emprunt 271-276 - **~8 occurrences** du motif « boucle for + comparaison d'id + HTTPException ».
3. **Comptage des emprunts en cours d'un livre** (variable `en_cours`) : lignes 55-58, 81-84, 245-248, et la variante 153-155 (interdiction de supprimer un livre emprunté).
4. **Validation de pagination** `skip >= 0` et `1 <= limit <= 50` : lignes 49-52 et 165-168 - **copié-collé à l'identique**.
5. **Vérification "le membre existe" → 401 « Membre inconnu »** : lignes 206-211, 221-226, 265-270.
6. **Liste des catégories autorisées** `["roman", "informatique", "histoire", "sciences"]` : lignes 97 et 126.
7. **Calcul `disponibles = exemplaires - en_cours`** : lignes 59, 85, 249.

### 3. Validation des données reçues

Elle est faite **à la main dans chaque route**, par des `if ... raise HTTPException` : ISBN = 13 caractères (93), année ≤ année courante (95 et 124), catégorie dans la liste (97 et 126), exemplaires ≥ 1 (99 et 128), email contient « @ » et « . » (184), type membre (186), email unique (188-190), pagination (49-52, 165-168).

Problèmes :

- Les règles sont **dispersées et dupliquées** : la liste des catégories existe à deux endroits ; si on en change une, l'autre route accepte encore l'ancienne valeur.
- **Seuls les paramètres déclarés `int`** (`skip`, `limit`, `annee`, `exemplaires`) sont contrôlés automatiquement par FastAPI. Tous les autres (`titre`, `auteur`, `isbn`, `cle`, `nom`, `email`, `type`, `idMembre`...) n'ont pas de type : vérifié en test - un **titre vide `""` est accepté** et un ISBN de 13 lettres `"abcdefghijklm"` passe (seule la longueur est vérifiée, pas les chiffres).
- Toutes les entrées arrivent en **query params** - la clé admin et l'email circulent dans l'URL (logs, historique navigateur).
- Incohérences : membre inconnu → **401** « Membre inconnu » (ce n'est ni un problème d'auth 401 ni un 404) ; les `POST` renvoient **200** et non **201**.

**Test `"exemplaires": "trois"`** : réponse **422** `int_parsing` (« unable to parse string as an integer »). FastAPI rejette la requête avant d'entrer dans la fonction, uniquement parce que `exemplaires: int` est typé. Cette validation existe donc par hasard du typage partiel, pas par conception - et elle s'applique au query param, pas à un corps JSON.

### 4. Valeurs écrites en dur (règles de la bibliothèque)

| Règle | Valeur | Ligne(s) |
|---|---|---|
| Clé admin | `"secret-biblio"` | 6 |
| Durée d'emprunt | `timedelta(days=14)` | 256 |
| Quota d'emprunts simultanés | 3 étudiant / 5 enseignant | 239-242 |
| Pénalité de retard | 0,5 € / jour | 285 |
| Catégories autorisées | roman, informatique, histoire, sciences | 97, 126 |
| Types de membre | etudiant, enseignant | 186 |
| Pagination | `limit` entre 1 et 50 | 51, 167 |
| Format ISBN | 13 caractères | 93 |
| Top livres dans /stats | 5 | 303 |

**Passage à 21 jours d'emprunt** : il suffit de modifier la ligne 256. Mais la valeur `14` n'a pas de nom dans le code - un développeur doit la retrouver en fouillant tout le fichier. La bonne solution est une **constante centralisée** (ex. `DUREE_EMPRUNT_JOURS = 21`), comme déjà fait pour `CLE_ADMIN`.

### 5. Routes protégées

- **Par clé admin** (query param `cle`, comparaison `!= CLE_ADMIN` → 401 « Clé admin invalide ») - 6 routes : `POST /livres` (91), `PUT /livres/{idLivre}` (116), `DELETE /livres/{idLivre}` (145), `GET /membres` (163), `GET /membres/{idMembre}` (174), `GET /stats` (295).
- **Par "membre connecté"** (`idMembre` doit exister dans MEMBRES → 401 « Membre inconnu ») - 3 routes : `GET /emprunts/moi` (205), `POST /emprunts` (220), `POST /emprunts/{idEmprunt}/retour` (264).

Le mécanisme : un **copier-coller du même `if` en tête de chaque route**, la clé passée en clair dans l'URL.

Si on oublie de la recopier dans une nouvelle route : **la route admin devient accessible à tout le monde, sans aucune erreur visible** - faille silencieuse. Rien ne garantit la protection à part la vigilance du développeur. (À noter : `POST /membres` ligne 183 n'a aucune garde - l'inscription est publique, ce qui est peut-être voulu.)

## Étape 1 - Décrire les données (Pydantic)

### Nombre de modèles : justification pour la ressource Livre

J'ai choisi **4 modèles** pour Livre :

| Modèle | Rôle | Pourquoi un modèle séparé |
|---|---|---|
| `LivreCreation` | corps de `POST /livres` | tous les champs obligatoires ; pas de `id` (généré par l'API) ni de `disponibles` (calculé) |
| `LivreModification` | corps de `PUT /livres/{idLivre}` | modification partielle : tous les champs optionnels ; `isbn` absent car le PUT d'origine ne permettait pas de le changer |
| `LivreReponse` | sortie de `POST`, `PUT` et `GET /livres/recherche` | contient `id`, pas de `disponibles` (la recherche ne le calculait pas) |
| `LivreDispoReponse` | sortie de `GET /livres` et `GET /livres/{idLivre}` | hérite de `LivreReponse` et ajoute `disponibles`, calculé depuis les emprunts en cours |

Un seul modèle aurait posé deux problèmes : imposer `id` et `disponibles` à la création (données que le client ne fournit pas), et autoriser la modification de `isbn` en PUT alors que la route d'origine ne le permettait pas. Mettre `disponibles` dans le modèle de base aurait cassé `/recherche`, qui retourne les livres sans ce champ.

Les autres ressources suivent le même principe : `MembreCreation`/`MembreReponse`, `EmpruntCreation`/`EmpruntReponse`, plus `RetourReponse` (forme composée) et `StatsReponse`/`TopLivre` pour `/stats`.

### Règles de validation déplacées dans les modèles

- ISBN : 13 chiffres via `pattern` (était : 13 caractères).
- année ≤ année courante via `Field(le=ANNEE_MAX)` (était : comparaison manuelle).
- categorie et type de membre : enums `Categorie` et `TypeMembre` (étaient : listes de chaînes en dur).
- exemplaires ≥ 1 via `Field(ge=1)`.
- email : `EmailStr` (était : test "contient @ et ." qui acceptait `a@b`).
- nom, prenom, titre, auteur : `min_length=1`.
- pagination : `Query(ge=0)` / `Query(ge=1, le=50)` dans la signature au lieu de `if` manuels.
- Restées dans les routes car ce sont des règles métier, pas du format : unicité de l'email (409), existence du livre/membre/emprunt (404), pénalité impayée (403), quota d'emprunts (403), disponibilité (409), garde admin (401).

### Changements de comportement justifiés (règle 1 du TP)

- Les erreurs de validation passent de **400 à 422** : c'est le code standard de FastAPI pour une entrée invalide, plus précis.
- `titre`/`auteur` vides et ISBN non numérique sont désormais rejetés : la règle existait implicitement (un livre a un titre, un ISBN-13 est numérique), le code d'origine ne la vérifiait pas.
- Les données d'écriture (POST/PUT) passent des query params au **corps JSON** : c'est ce qui permet la validation par modèle et c'est l'usage standard REST. Les URL et méthodes ne changent pas.

## Étape 2 - Découper l'application

### Arborescence choisie

```
biblio/
├── main.py                  # point d'entrée : `from app.main import app` (rien d'autre)
├── requirements.txt
├── ANALYSE.md
├── tests/test_api.py
└── app/
    ├── __init__.py
    ├── main.py              # app FastAPI + include_router uniquement
    ├── constantes.py        # règles métier : CLE_ADMIN, 14 jours, quotas 3/5,
    │                        #   pénalité 0.5/j, top 5, pagination max 50
    ├── donnees.py           # LIVRES, MEMBRES, EMPRUNTS + helpers trouver_* / nb_emprunts_*
    ├── modeles.py           # fiches Pydantic (étape 1)
    ├── dependances.py       # Depends réutilisables (étape 3)
    └── routeurs/
        ├── __init__.py
        ├── accueil.py       # GET /
        ├── livres.py        # routeur public + routeur_admin (même préfixe /livres)
        ├── membres.py       # routeur public + routeur_admin (même préfixe /membres)
        ├── emprunts.py
        └── stats.py
```

Chaque ressource = un fichier : un bug sur les emprunts se corrige dans `routeurs/emprunts.py`. Les tags sont identiques dans les deux routeurs d'un même préfixe, donc `/docs` regroupe tout sous "livres", "membres", etc.

### Problème rencontré pendant le découpage

Le préfixe `/membres` mélange une route publique (`POST /membres`, inscription) et des routes admin (`GET /membres`, `GET /membres/{id}`). Impossible de protéger le routeur entier sans bloquer l'inscription. Solution : **deux routeurs de même préfixe** dans le même fichier, `routeur` (public) et `routeur_admin` (avec `dependencies=[Depends(verifier_admin)]`). Même situation et même solution pour `/livres` (GET publics, POST/PUT/DELETE admin).

## Étape 3 - Supprimer les répétitions avec Depends

| Répétition relevée à l'étape 0 | Dépendance créée | Routes qui l'utilisent |
|---|---|---|
| Garde admin `if cle != CLE_ADMIN` x6 (91-92, 116-117, 145-146, 163-164, 174-175, 295-296) | `verifier_admin` - appliquée au **routeur entier** via `dependencies=[Depends(...)]` | POST/PUT/DELETE `/livres`, GET `/membres`, GET `/membres/{id}`, GET `/stats` |
| Recherche livre par id + 404 (79-85, 118-123, 147-152) | `obtenir_livre_ou_404` | GET/PUT `/livres/{idLivre}` |
| Recherche membre par id + 404 (176-179) | `obtenir_membre_ou_404` | GET `/membres/{idMembre}` |
| Vérif membre connu -> 401 (206-211, 221-226, 265-270) | `obtenir_membre_connecte` | GET `/emprunts/moi`, POST `/emprunts/{id}/retour` |
| Recherche emprunt + 404 (271-276) | `obtenir_emprunt_ou_404` | POST `/emprunts/{id}/retour` (via `verifier_retour_autorise`) |
| Pagination skip/limit identique (49-52, 165-168) | `pagination` | GET `/livres`, GET `/membres` |
| Comptage `en_cours` par livre (55-58, 81-84, 153-155, 245-248) | `nb_emprunts_en_cours_livre` (helper donnees.py) utilisé par `livre_avec_disponibles` et `verifier_livre_supprimable` | GET `/livres(/,/{id})`, DELETE `/livres/{id}`, POST `/emprunts` |
| Bloc des 5 vérifications d'emprunt (221-250) | `verifier_emprunt_autorise` | POST `/emprunts` |
| Bloc des 4 vérifications de retour (265-280) | `verifier_retour_autorise` | POST `/emprunts/{idEmprunt}/retour` |

**Dépendances chaînées** (une dépendance en utilise une autre) :

- `livre_avec_disponibles` -> `obtenir_livre_ou_404` (livre trouvé, puis calcul `disponibles`)
- `verifier_livre_supprimable` -> `obtenir_livre_ou_404` (livre trouvé, puis 409 si emprunté)
- `verifier_retour_autorise` -> `obtenir_membre_connecte` **et** `obtenir_emprunt_ou_404` (double chaînage, ordre 401 puis 404 conservé)

**Protection de groupe** : `verifier_admin` est passée à 3 routeurs entiers (`/livres` admin, `/membres` admin, `/stats`). Une nouvelle route ajoutée dans ces routeurs est protégée automatiquement : la faille silencieuse relevée à l'étape 0 n'est plus possible.

## Étape 4 - Prouver que rien n'est cassé

Scénarios vérifiés dans `/docs` (colonne "après") et dans `tests/test_api.py` (12 tests pytest, tous verts).

| # | Requête | Avant refactoring | Après refactoring |
|---|---|---|---|
| 1 | `GET /livres?limit=1` | 200, liste avec `disponibles` | 200, identique |
| 2 | `GET /livres/NOPE` | 404 "Livre NOPE introuvable" | 404, identique |
| 3 | `POST /livres` exemplaires `"trois"` | 422 `int_parsing` (query) | 422 (corps JSON) - le code reste 422 |
| 4 | `POST /livres` categorie `"poesie"` | 400 "Catégorie inconnue" | 422 - code de validation standard FastAPI (justifié étape 1) |
| 5 | `POST /livres` sans `cle` | 422 (paramètre requis) | 422, identique |
| 6 | `POST /livres` `cle=nope` | 401 "Clé admin invalide" | 401, identique |
| 7 | `POST /membres` email déjà utilisé | 409 "Email déjà utilisé" | 409, identique |
| 8 | `POST /emprunts` `idMembre=M999` | 401 "Membre inconnu" | 401, identique |
| 9 | `POST /emprunts` `idMembre=M002` | 403 "Pénalité impayée" | 403, identique |
| 10 | `POST /emprunts/E004/retour` | 409 "Livre déjà retourné" | 409, identique |
| 11 | `POST /emprunts/E001/retour?idMembre=M003` | 403 "pas le vôtre" | 403, identique |
| 12 | `GET /stats?cle=nope` | 401 | 401, identique |
| 13 | `DELETE /livres/L001` (emprunté) | 409 "actuellement emprunté" | 409, identique |

Cas d'erreur : lignes 2 à 13 (11 cas). Seuls changent les codes 400 -> 422 sur la validation de format, comme documenté à l'étape 1.
