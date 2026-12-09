Étape 0 : 
1- Il y a 4 : livres, membres, emprunts et stats
Livres :	GET /livres (liste), GET /livres/recherche, GET /livres/{idLivre}, POST /livres (ajouter), PUT /livres/{idLivre}(modifier), DELETE /livres/{idLivre}	143
Membres :	GET /membres (liste), GET /membres/{idMembre}, POST /membres (inscription)
Emprunts :	GET /emprunts/moi, POST /emprunts (emprunter), POST /emprunts/{idEmprunt}/retour
Statistiques :	GET /stats	
2- 
la cle d admin : "if cle != CLE_ADMIN " 6 fois, lignes: 91, 116, 145, 163, 174, 295
la recherche d'un membre : "Membre inconnu" 3 fois, 211, 226, 270
Valider les champs d'un livre : "année, catégorie, exemplaires" 2 fois => ajout et modification ,lignes : 95-100 et 124-129
pagination : skip et limit, lignes : 49-52, 165-168
3-
la validation des données : dans le corps de chaque fonction, avec des if ... raise HTTPException :
lignes 49-52 : skip et limit (livres)
lignes 93-100 : isbn, année, catégorie, exemplaires (ajout d'un livre)
lignes 124-129 : année, catégorie, exemplaires (modification)
lignes 165-168 : skip et limit (membres)
lignes 184-187 : email et type (inscription)

problemes: 
* Beaucoup de paramètres n'ont aucun type (titre, auteur, isbn, categorie, email, type, idMembre...)
* Les contrôles sont faibles : l'email est « valide » dès qu'il contient @ et . (ligne 184) ; l'ISBN est valide s'il a 13 caractères, même des lettres (ligne 93)
* La validation est mélangée avec la logique métier, donc le code est long et dur à lire.
Que se passe-t-il avec "exemplaires": "trois" ? Dans ajouter_livre, exemplaires est typé int (ligne 90). FastAPI refuse donc tout seul la valeur et répond 422 (« Input should be a valid integer ») avant même d'entrer dans la fonction.
4-
"secret-biblio" : La clé admin (écrite dans le code !)
timedelta(days=14) : Max d'emprunts : étudiant / enseignant
["roman", "informatique", "histoire", "sciences"] : Catégories autorisées (écrite 2 fois)
["etudiant", "enseignant"] : Types de membres
1 et 50 / défaut 0 et 10 : Limites de pagination
*Si la bibliothèque passe à 21 jours d'emprunt : il faut changer days=14 en days=21 à la ligne 256 (dans emprunter_livre)
5-
Protégées :
POST /livres (91), PUT /livres/{id} (116), DELETE /livres/{id} (145)
GET /membres (163), GET /membres/{id} (174)
GET /stats (295)
« Protégées » par idMembre (il faut un membre qui existe) : GET /emprunts/moi, POST /emprunts, POST /emprunts/{id}/retour. C'est une protection très faible : il n'y a pas de mot de passe, n'importe qui peut envoyer l'id d'un autre membre.
* Pas protégées : GET /, GET /livres, GET /livres/recherche, GET /livres/{id}, POST /membres.
Comment ? En recopiant à la main les 2 lignes if cle != CLE_ADMIN: raise HTTPException(401) au début de chaque fonction
* Si on oublie de la recopier dans une nouvelle route : la route est ouverte à tout le monde, sans aucun avertissement ni erreur. C'est un risque de sécurité

Etape 1 : 

| Modèle         | Sert à                 | Champs                                             | Pourquoi séparé ? |
|---             |---                     |---                                                 |---              |               
| `LivreCreate` | `POST /livres` (entrée) | titre, auteur, isbn, annee, categorie, exemplaires : **tous obligatoires** | À la création on a besoin de tout. Contient les règles : ISBN de 13 caractères, année ≤ année en cours, exemplaires ≥ 1, catégorie dans une liste fermée. |
| `LivreUpdate` | `PUT /livres/{id}` (entrée) | titre, auteur, annee, categorie, exemplaires : **tous optionnels** | On peut ne modifier qu'un champ. Pas d'`isbn` car la route actuelle ne le permet pas. Mêmes règles, appliquées seulement si le champ est envoyé. |
| `Livre` | Sortie de `recherche`, `POST`, `PUT` | `id` + les champs du livre | Le client ne choisit pas l'`id`, c'est le serveur qui le crée : il n'existe qu'en sortie. |
| `LivreDetail` | Sortie de `GET /livres` et `GET /livres/{id}` | comme `Livre` + `disponibles` | Ces deux routes renvoient en plus le nombre d'exemplaires disponibles, calculé par le serveur. |

**Pourquoi pas un seul modèle ?**
- Créer : tout est obligatoire. Modifier : tout est optionnel. Un seul modèle ne peut pas faire les deux.
- L'`id` et `disponibles` sont **calculés par le serveur** : le client ne doit pas pouvoir les envoyer.
- Séparer entrée et sortie évite de renvoyer par erreur des champs qu'on ne veut pas montrer.

**Listes fermées :** la catégorie (`roman`, `informatique`, `histoire`, `sciences`) et le type de membre (`etudiant`, `enseignant`) deviennent des `Enum` ou des `Literal[...]`. FastAPI affiche alors la liste dans `/docs` et refuse toute autre valeur.
Étape 2 : Découper l'application

### Arborescence proposée (à dessiner AVANT de créer)

```
biblio_api/
├── main.py                 # point d'entrée : crée l'app et branche les routeurs (aucune route)
├── config.py               # TOUTES les règles : clé admin, 14 jours, 0.5 €, 3/5 emprunts, catégories...
├── database.py             # les données en mémoire (LIVRES, MEMBRES, EMPRUNTS)
├── dependencies.py         # les fonctions Depends (clé admin, chercher un membre, un livre, pagination...)
├── schemas/
│   ├── livre.py            # LivreCreate, LivreUpdate, Livre, LivreDetail
│   ├── membre.py
│   └── emprunt.py
└── routers/
    ├── livres.py           # routes /livres        (tag "livres")
    ├── membres.py          # routes /membres       (tag "membres")
    ├── emprunts.py         # routes /emprunts      (tag "emprunts")
    └── stats.py            # route  /stats         (tag "stats")
```

**Pour un bug sur les emprunts → on ouvre `routers/emprunts.py`.**
**Pour changer la durée d'emprunt → on ouvre `config.py` (un seul endroit).**
`/docs` : chaque routeur a son `tags=[...]`, donc les routes d'une même ressource sont regroupées.

### Un problème rencontré pendant le découpage

**Problème :** l'ordre des routes. `GET /livres/recherche` doit être déclarée **avant** `GET /livres/{idLivre}`. Sinon FastAPI croit que « recherche » est un `idLivre` et répond 404 « Livre recherche introuvable ».
**Solution :** garder `/recherche` au-dessus de `/{idLivre}` dans `routers/livres.py`.

Étape 3 — Supprimer les répétitions avec `Depends`

| Répétition relevée (étape 0) | Dépendance créée | Routes qui l'utilisent |
|---|---|---|
| 1. Vérification de la clé admin (6 fois) | `verifier_cle_admin` | Appliquée à tout le routeur `/membres` et `/stats` (`APIRouter(dependencies=[Depends(verifier_cle_admin)])`) + `POST`, `PUT`, `DELETE /livres` route par route |
| 2. Chercher un membre + 401 (3 fois) | `get_membre_courant(idMembre)` | `GET /emprunts/moi`, `POST /emprunts`, `POST /emprunts/{id}/retour` |
| 3. Chercher un livre + 404 | `get_livre(idLivre)` | `GET /livres/{id}`, `PUT /livres/{id}`, `DELETE /livres/{id}`, `POST /emprunts` |
| 4. Compter les exemplaires empruntés | `get_disponibles(livre = Depends(get_livre))` ← **utilise une autre dépendance** | `GET /livres/{id}`, `POST /emprunts` |
| 5. Pagination `skip` / `limit` (2 fois) | `pagination(skip, limit)` | `GET /livres`, `GET /membres` |
| 6. Chercher un membre par id dans l'URL (admin) | `get_membre(idMembre)` | `GET /membres/{id}` |

**Points exigés :**
- Au moins 5 dépendances :  (6 ci-dessus).
- Une dépendance qui en utilise une autre : `get_disponibles` utilise `get_livre`.
- Une protection sur un **groupe** de routes :  `verifier_cle_admin` posée une seule fois sur le routeur `/membres` (et `/stats`). Une nouvelle route ajoutée dans ce fichier est protégée **automatiquement**, on ne peut plus l'oublier.

*(Remarque : `/membres` contient aussi `POST /membres` (inscription), qui est publique. Il faut donc soit la mettre dans un autre routeur, soit protéger route par route. À vous de choisir et de justifier.)

Étape 4 — Prouver que rien n'est cassé

Les colonnes « Avant » ont été obtenues en lançant le `main.py` d'origine. La colonne « Après » est à remplir en relançant les mêmes requêtes sur la version refactorée, dans `/docs`.

Les requêtes sont envoyées sous forme de paramètres dans l'URL (query params), comme dans le code d'origine.

| # | Type | Requête | Avant | Après |
|---|---|---|---|---|
| 1 | Normal | `GET /livres/L001` | 200, `disponibles: 2` (3 exemplaires − 1 emprunté) | *à remplir* |
| 2 | Erreur | `GET /livres/L999` | 404 `Livre L999 introuvable` | *à remplir* |
| 3 | Erreur | `GET /membres?cle=x` (mauvaise clé) | 401 `Clé admin invalide` | *à remplir* |
| 4 | Erreur | `POST /livres` avec `isbn=123` (clé admin correcte) | 400 `L'ISBN doit faire 13 caractères` | *à remplir* (le code peut passer à 422, à justifier) |
| 5 | Erreur | `POST /emprunts?idMembre=M002&idLivre=L002` (M002 a une pénalité de 2,5) | 403 `Pénalité impayée : emprunt refusé` | *à remplir* |
| 6 | Erreur | `POST /livres` avec `exemplaires=trois` | 422 `Input should be a valid integer` | *à remplir* |
| 7 | Erreur | `POST /emprunts?idMembre=M004&idLivre=L005` (le seul exemplaire est déjà emprunté) | 409 `Plus d'exemplaire disponible` | *à remplir* |
| 8 | Normal | `POST /emprunts?idMembre=M001&idLivre=L002` | 200, nouvel emprunt `E006`, retour prévu dans 14 jours | *à remplir* |
| 9 | Erreur | `POST /emprunts/E002/retour?idMembre=M003` (pas son emprunt) | 403 `Cet emprunt n'est pas le vôtre` | *à remplir* |
| 10 | Normal | `POST /emprunts/E002/retour?idMembre=M001` (rendu en retard) | 200, `jours_de_retard: 6`, `penalite: 3.0` | *à remplir* |

Remarque : les scénarios 8 et 10 modifient les données en mémoire. Redémarrez le serveur (`uvicorn`) avant de refaire les tests « après », pour partir du même état de départ. Les jours de retard dépendent de la date du jour (valeurs obtenues le 09/12/2026).

**Attendu après refactoring :** mêmes résultats, sauf éventuellement les messages et codes de **validation** (ex. 400 → 422 pour le scénario 4 si l'ISBN est vérifié par Pydantic), à justifier dans cette section.