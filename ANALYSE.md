# Analyse - TP Refactoring BiblioAPI

## Étape 0 - Observation

J'ai lu tout `main.py` et j'ai lancé l'API en local (port 8001 chez moi, le 8000 était déjà pris par autre chose). J'ai testé pas mal de routes dans `/docs` et avec `curl` pour voir ce qui se passe vraiment, pas juste en lisant le code.

### 1. Les ressources et les routes

Il y a 3 ressources métier : les livres, les membres et les emprunts.

- **Livres** : `GET /livres`, `GET /livres/recherche`, `GET /livres/{idLivre}`, `POST /livres`, `PUT /livres/{idLivre}`, `DELETE /livres/{idLivre}`
- **Membres** : `GET /membres`, `GET /membres/{idMembre}`, `POST /membres`
- **Emprunts** : `GET /emprunts/moi`, `POST /emprunts`, `POST /emprunts/{idEmprunt}/retour`

Plus `GET /` qui sert juste à vérifier que l'API répond, et `GET /stats` qui fait des statistiques globales à partir des trois listes en même temps (donc ce n'est pas vraiment une ressource à part, ça agrège les autres).

### 2. Les blocs de code répétés

J'en ai trouvé plus de 4 facilement, le code est assez répétitif :

1. **La vérification de la clé admin.** Le bloc `if cle != CLE_ADMIN: raise HTTPException(status_code=401, detail="Clé admin invalide")` est copié-collé à l'identique à 6 endroits : lignes 91-92, 116-117, 144-146, 163-164, 174-175 et 294-296.
2. **Chercher un livre par son id dans `LIVRES`.** La boucle `for livre in LIVRES: if livre["id"] == idLivre: ...` revient aux lignes 79-80, 119-121, 148-150 et 228-230 (presque identique chaque fois, juste ce qu'on fait avec `livre_trouve` qui change).
3. **Chercher un membre par son id dans `MEMBRES`.** Même principe aux lignes 206-209 (dans `mes_emprunts`), 221-224 (dans `emprunter_livre`) et 265-268 (dans `retourner_livre`).
4. **Compter les exemplaires actuellement empruntés d'un livre.** La boucle qui parcourt `EMPRUNTS` et compte ceux où `date_retour is None` pour un livre donné est dupliquée lignes 55-58, 81-84 et 245-248.
5. (bonus) La liste des catégories valides `["roman", "informatique", "histoire", "sciences"]` est écrite en dur deux fois, lignes 97 et 126. Et la vérification `skip`/`limit` est aussi dupliquée entre `lister_livres` (49-52) et `lister_membres` (165-168).

### 3. La validation des données

Il n'y a pas d'endroit centralisé pour la validation, c'est fait à la main avec des `if ... raise HTTPException` au début de chaque fonction qui en a besoin. Et en fait il y a deux systèmes de validation complètement différents qui se superposent sans que ce soit voulu :

- Pour les paramètres typés en Python (`annee: int`, `exemplaires: int`, `skip: int`, `limit: int`), FastAPI fait la validation automatiquement via Pydantic avant même d'entrer dans la fonction.
- Pour tout le reste (titre, auteur, isbn, categorie, nom, prenom, email, type...), il n'y a aucun typage donc aucune validation automatique. Seuls certains champs sont vérifiés à la main (longueur de l'isbn, catégorie dans la liste, email qui contient "@" et "."), et le reste n'est tout simplement pas vérifié (rien n'empêche un titre vide par exemple).

J'ai testé ce qui se passe avec `POST /livres` et `exemplaires=trois` :

```
curl -X POST "http://127.0.0.1:8001/livres?cle=secret-biblio&titre=Test&auteur=X&isbn=1234567890123&annee=2020&categorie=roman&exemplaires=trois"
```

Résultat : code **422**, pas 400, avec un message généré automatiquement par FastAPI/Pydantic :
```
{"detail":[{"type":"int_parsing","loc":["query","exemplaires"],"msg":"Input should be a valid integer, unable to parse string as an integer","input":"trois"}]}
```

C'est intéressant parce que ce format (`detail` est une liste de dicts) est complètement différent des erreurs qu'on écrit à la main, qui donnent `{"detail": "un message en français"}` avec un code 400/401/404/409. Du point de vue d'un client de l'API, c'est deux contrats d'erreur différents selon le champ qui a un problème, et ce n'est pas volontaire, c'est juste parce qu'une partie des champs sont typés et l'autre pas.

### 4. Les valeurs métier codées en dur

J'ai relevé :
- `CLE_ADMIN = "secret-biblio"` ligne 6
- la durée d'emprunt, `timedelta(days=14)`, ligne 256, dans `emprunter_livre`
- le nombre max d'emprunts simultanés : 3 pour un étudiant, 5 pour un enseignant, lignes 239-242
- la pénalité de retard, 0.5 par jour de retard, ligne 285, dans `retourner_livre`
- les catégories autorisées (lignes 97 et 126, en double comme dit plus haut)
- la limite de pagination, max 50, lignes 52 et 168

Pour passer à 21 jours d'emprunt, il n'y a qu'une seule ligne à changer pour l'instant (la 256), parce que la durée n'est utilisée que là. Mais c'est un peu de la chance : si demain on veut afficher ailleurs "votre emprunt dure X jours" ou calculer un rappel à mi-parcours, il faudrait retrouver ce `14` à la main dans tout le fichier. Rien n'empêche qu'il se retrouve dupliqué comme les autres valeurs. C'est exactement le genre de règle qui devrait être une constante nommée unique, pas une valeur en dur dans une fonction.

### 5. Les routes protégées

En testant chaque route j'ai trouvé 3 catégories :

- **Protégées par la vraie clé admin** (`cle == CLE_ADMIN` vérifié) : `POST /livres`, `PUT /livres/{idLivre}`, `DELETE /livres/{idLivre}`, `GET /membres`, `GET /membres/{idMembre}`, `GET /stats`.
- **"Protégées" seulement par un `idMembre` donné en paramètre**, sans aucune vérification d'identité derrière (pas de mot de passe, pas de token) : `GET /emprunts/moi`, `POST /emprunts`, `POST /emprunts/{idEmprunt}/retour`. J'ai testé `GET /emprunts/moi?idMembre=M002` sans rien d'autre et ça marche, ça retourne les emprunts de M002. N'importe qui qui connaît (ou devine) l'id d'un membre peut voir ses emprunts à sa place, le `idMembre` sert d'identifiant, pas vraiment d'authentification.
- **Pas protégées du tout** : `GET /`, `GET /livres`, `GET /livres/recherche`, `GET /livres/{idLivre}`, `POST /membres` (n'importe qui peut s'inscrire sans clé, j'ai testé, ça renvoie direct un 200 avec un nouveau membre créé).

Si on ajoute une nouvelle route et qu'on oublie de copier le bloc `if cle != CLE_ADMIN: ...`, rien ne le signale : pas d'erreur, pas de warning, la route est juste accessible à tout le monde silencieusement. Comme la protection est un copier-coller manuel répété 6 fois, c'est typiquement le genre d'erreur qui arrive facilement sous pression (ou en relisant vite). C'est pour moi l'argument principal pour utiliser une dépendance FastAPI appliquée au niveau d'un groupe de routes plutôt qu'un `if` recopié dans chaque fonction (ce que je ferai à l'étape 3).

## Étape 1 - Modèles Pydantic

### Combien de modèles par ressource, et pourquoi

Pour chaque ressource j'ai regardé si la forme des données change selon le moment (création / modification / réponse), et j'ai fait un modèle seulement quand la forme change vraiment, pas par principe.

**Livres : 3 modèles.**
- `LivreCreate` (tout obligatoire : titre, auteur, isbn, annee, categorie, exemplaires)
- `LivreUpdate` (les mêmes champs mais tous optionnels, parce que `PUT /livres/{id}` dans le code actuel permet déjà de ne modifier qu'un seul champ à la fois - si je mettais tout obligatoire je casserais ce comportement)
- `LivreResponse` (ajoute `id` qui n'existe pas encore à la création, et surtout `disponibles`, qui est une valeur *calculée* à partir des emprunts en cours, pas une donnée qu'on stocke)

Je ne pouvais pas me contenter d'un seul modèle `Livre` réutilisé partout : à la création il n'y a pas d'`id` encore, et `disponibles` n'a pas de sens avant qu'un livre existe. Et je ne pouvais pas fusionner Create/Update parce que l'update doit accepter des champs absents sans lever d'erreur (sinon on serait obligé de renvoyer tout le livre à chaque PUT, ce qui n'est pas comment l'API fonctionne aujourd'hui).

**Membres : 2 modèles.**
- `MembreCreate` (nom, prenom, email, type)
- `MembreResponse` (ajoute id et penalite, qui sont gérés par le serveur, jamais par le client)

Pas de `MembreUpdate` : il n'existe pas de route `PUT /membres/{id}` dans l'API actuelle, et la règle n°1 du README dit que je ne dois pas changer les routes existantes. Créer un modèle pour une route qui n'existe pas n'aurait aucun sens.

**Emprunts : 3 modèles.**
- `EmpruntCreate` (idMembre, idLivre, pour `POST /emprunts`)
- `EmpruntResponse` (toutes les infos d'un emprunt stocké)
- `RetourResponse` (pas vraiment un "emprunt", c'est la réponse composée de `POST /emprunts/{id}/retour`, qui renvoie l'emprunt + le nombre de jours de retard + la pénalité - ces trois infos ensemble, donc un modèle à part qui imbrique `EmpruntResponse`)

J'ai ajouté deux enums en plus, `CategorieLivre` et `TypeMembre`, pour remplacer les `if valeur not in [...]` écrits à la main (dupliqués en plus, cf étape 0 point 5). Avec un enum, FastAPI valide et documente automatiquement les valeurs possibles dans `/docs`, alors qu'avant il fallait lire le code pour savoir qu'un livre ne pouvait être que "roman", "informatique", "histoire" ou "sciences".

### Ce que j'ai sciemment choisi de NE PAS faire, et pourquoi

- **Pas de `response_model` sur `POST /livres` et `PUT /livres/{id}`.** Le dict renvoyé par ces deux routes n'a jamais contenu `disponibles` (je l'ai vérifié avant de toucher au code, en relisant `lister_livres` vs `ajouter_livre` dans l'original). Si j'avais mis `response_model=LivreResponse` dessus, FastAPI aurait exigé un champ `disponibles` qui n'existe pas à cet endroit, et j'aurais dû l'ajouter — ce qui change la réponse renvoyée au client. Le README dit explicitement que *"seuls les codes de statut et les messages d'erreur de validation peuvent évoluer"*, pas le contenu d'une réponse qui fonctionne. Donc j'ai laissé ces deux routes retourner un dict simple, sans modèle de sortie.
- **Pas de `response_model` sur `GET /livres/recherche` non plus**, pour la même raison : en relisant l'original je me suis rendu compte que cette route ne calcule jamais `disponibles`, contrairement aux deux autres routes GET sur les livres (`/livres` et `/livres/{id}`). C'est probablement un oubli du développeur précédent, mais je ne le corrige pas ici puisque ce n'est pas demandé et que ça changerait le contenu de la réponse.
- **La clé admin (`cle`) reste un paramètre à part, hors des modèles.** Ce n'est pas une donnée métier du livre ou du membre, c'est une histoire d'autorisation. La mélanger dans `LivreCreate` par exemple aurait été bizarre conceptuellement (pourquoi un livre aurait un champ "cle" ?) et aurait rendu le modèle impossible à réutiliser proprement pour une réponse. Je garde `cle` tel qu'il est pour l'instant, je m'attends à remplacer ça par une dépendance à l'étape 3.
- **`GET /emprunts/moi` et `POST /emprunts/{id}/retour` gardent `idMembre` en paramètre simple**, je ne l'ai pas mis dans un modèle. Ce n'est pas une donnée de création, c'est utilisé comme une preuve d'identité (bancale, cf étape 0 point 5), donc ça n'a pas la même nature que les champs d'un `EmpruntCreate`.

### Effet de bord assumé : body JSON au lieu de query params

Avant, `POST /livres` et les autres créations/modifications prenaient leurs données en paramètres d'URL (`?titre=...&auteur=...`). Avec un modèle Pydantic comme paramètre, FastAPI les attend maintenant dans le corps de la requête en JSON. Les URLs ne changent pas (toujours `POST /livres`), mais la façon d'envoyer les données change. J'ai hésité, mais je pense que c'est justifié : c'est exactement le but de l'étape 1 ("décrire la forme des données en entrée... pour que FastAPI les valide automatiquement"), et un corps JSON structuré est la façon normale d'utiliser des modèles Pydantic avec FastAPI. Le paramètre `cle`, lui, reste en query string puisqu'il n'est pas dans un modèle.

### Validation : ce qui a changé, et pourquoi c'est acceptable

Toutes les règles de validation qui existaient avant existent toujours (isbn = 13 caractères, année pas dans le futur, catégorie valide, au moins 1 exemplaire, email valide, type valide). Ce qui change, c'est :
- le **code HTTP** : les erreurs qui étaient en 400 fait à la main passent en 422 (le code standard de FastAPI/Pydantic pour une erreur de validation sur le corps de la requête) ;
- le **format du message** : avant c'était `{"detail": "un message en français"}`, maintenant c'est le format détaillé de Pydantic avec le nom du champ, le type d'erreur, etc.
- pour l'email, j'ai remplacé le test `"@" in email and "." in email` par `EmailStr` de Pydantic, qui est une vraie validation d'adresse email (plus stricte, donc plus fiable) au lieu d'un test très approximatif.

J'ai testé chaque cas d'erreur un par un (voir les commandes dans mes notes de test) pour vérifier qu'ils sont toujours bien bloqués, juste avec un code et un message différents. C'est exactement ce que le README autorise à l'étape 1 : *"seuls les codes de statut et les messages d'erreur de validation peuvent évoluer, à condition de les justifier"* - ce que je viens de faire ici.

## Étape 2 - Découpage en projet

### Arborescence proposée (avant de la créer)

En regardant un autre petit projet FastAPI du même genre fait par l'organisation (dépôt `data`, une API de capteurs de ruches), j'ai vu qu'ils utilisent une organisation assez simple, en français, que je reprends pour rester cohérente avec ce qui est probablement attendu dans ce cours :

```
biblio/
├── main.py                # crée l'app FastAPI et inclut les routeurs, c'est tout
├── data.py                 # données en mémoire (LIVRES, MEMBRES, EMPRUNTS)
│                           # + constantes métier (CLE_ADMIN, durée d'emprunt,
│                           # pénalité de retard, limites d'emprunt, pagination)
├── modeles.py               # enums + modèles Pydantic (étape 1)
└── routeurs/
    ├── __init__.py
    ├── apitest.py            # la route "/"
    ├── livres.py
    ├── membres.py
    ├── emprunts.py
    └── stats.py
```

Je ne crée pas encore `dependances.py` (prévu dans le modèle `data/`) : à ce stade il serait vide puisque les dépendances FastAPI arrivent à l'étape 3. Je préfère l'ajouter quand il aura vraiment un contenu plutôt que de committer un fichier vide juste pour "faire comme le modèle".

Je mets `/stats` et `/` dans leur propre routeur même s'ils ne correspondent pas à une ressource au sens strict (livre/membre/emprunt), parce qu'ils ont chacun leur propre tag dans l'API actuelle (`apiTest` et `stats`) - les regrouper ailleurs aurait mélangé des tags différents dans un même fichier.

### Centraliser les règles métier

Je mets toutes les constantes métier (`CLE_ADMIN`, durée d'emprunt, pénalité par jour de retard, limites d'emprunt par type de membre, limite de pagination) en haut de `data.py`, à côté des données qu'elles concernent. Avant, ces valeurs étaient écrites en dur directement dans chaque fonction de route (cf étape 0 point 4). Maintenant, pour passer à 21 jours d'emprunt par exemple, il y a une seule constante à changer (`DUREE_EMPRUNT_JOURS`), peu importe combien de routes s'en servent un jour.

J'ai aussi remplacé le `if/else` qui choisissait 3 ou 5 emprunts max selon le type de membre par un dictionnaire `MAX_EMPRUNTS_PAR_TYPE = {"etudiant": 3, "enseignant": 5}`. Ça revient au même, mais ça centralise aussi cette règle avec les autres au lieu de la laisser dans la logique de la route `emprunter_livre`.

### Problème rencontré et solution

En découpant `/livres/recherche` et `/livres/{idLivre}` dans `routeurs/livres.py`, j'ai fait attention à **garder le même ordre de déclaration** qu'avant : `recherche` doit être déclaré avant `{idLivre}`. FastAPI (comme Starlette derrière) teste les routes dans l'ordre où elles sont enregistrées, donc si `{idLivre}` était déclaré en premier, un appel à `GET /livres/recherche` serait capturé par la route `{idLivre}` (en traitant "recherche" comme un id de livre), et renverrait une 404 "Livre recherche introuvable" au lieu de faire une recherche. Ce n'était pas un problème dans le fichier d'origine puisque tout était à plat dans le même fichier, dans le bon ordre - mais en répartissant le code dans plusieurs fichiers il fallait vérifier que je ne changeais pas cet ordre par accident. J'ai testé `GET /livres/recherche?categorie=roman` après coup pour m'assurer qu'elle renvoyait bien une liste de livres, pas une 404.

Deuxième petit problème, plus bête : après avoir déplacé la validation de l'année dans `modeles.py` (étape 1), j'avais laissé `from datetime import date` inutilisé en haut de `routeurs/livres.py` - un import mort qui ne servait plus à rien une fois le code déplacé. Je l'ai supprimé en relisant le fichier.

## Étape 3 - Dépendances

### Tableau répétition -> dépendance -> routes

| Répétition relevée à l'étape 0 | Dépendance créée | Routes qui l'utilisent |
|---|---|---|
| Vérification `cle != CLE_ADMIN` copiée 6 fois | `verifier_cle_admin` | Groupe entier `router_admin` de `livres.py` (POST/PUT/DELETE), groupe entier `router_admin` de `membres.py` (GET liste, GET par id), et `GET /stats` |
| Boucle "chercher un livre par id" (4 fois) | `obtenir_livre_existant` (idLivre en chemin) et `obtenir_livre_de_la_demande` (idLivre dans le corps de la requête) | `PUT /livres/{idLivre}`, `DELETE /livres/{idLivre}` pour la première ; `POST /emprunts` pour la deuxième |
| Boucle "chercher un membre par id" (3 fois) | `membre_identifie` (idMembre en query) et `obtenir_membre_de_la_demande` (idMembre dans le corps) | `GET /emprunts/moi` et `POST /emprunts/{idEmprunt}/retour` pour la première ; `POST /emprunts` pour la deuxième |
| Boucle "chercher un emprunt par id" + vérification que l'emprunt appartient au membre, dans `retourner_livre` | `recuperer_emprunt_du_membre` - celle-ci chaine `membre_identifie` pour savoir qui fait la demande avant de vérifier que l'emprunt lui appartient | `POST /emprunts/{idEmprunt}/retour` |

Ça fait 6 dépendances au total, dont une qui en chaine une autre (`recuperer_emprunt_du_membre` dépend de `membre_identifie`), et deux qui sont posées sur un groupe entier de routes via `APIRouter(dependencies=[...])` plutôt que sur chaque route une par une.

### Pourquoi deux routeurs par ressource (public / admin)

Le problème qu'il fallait résoudre à l'étape 0 point 5, c'est qu'oublier le `if cle != CLE_ADMIN` sur une nouvelle route ne provoque aucune erreur, aucun avertissement. Pour vraiment éliminer ce risque, poser la dépendance route par route avec `Depends(...)` dans chaque fonction ne suffit pas, puisqu'on peut toujours en oublier une en écrivant une nouvelle route plus tard - exactement le même problème qu'avant, juste déplacé.

La vraie solution, c'est de poser la dépendance au niveau du routeur avec `APIRouter(dependencies=[Depends(verifier_cle_admin)])`. Mais `/livres` et `/membres` mélangent des routes publiques et des routes admin (ex: n'importe qui peut consulter `/livres` ou s'inscrire via `POST /membres`, mais seul l'admin peut ajouter/modifier/supprimer un livre ou consulter la liste des membres). Je ne pouvais donc pas appliquer la dépendance sur un seul routeur "livres" qui contiendrait tout, ça aurait protégé des routes qui doivent rester publiques - un changement de comportement que je n'ai pas le droit de faire.

J'ai donc séparé chaque ressource en deux `APIRouter` avec le même `prefix` (ex: `/livres`) : un routeur public sans dépendance, et un routeur admin avec `dependencies=[Depends(verifier_cle_admin)]` posée une fois pour tout le routeur. Les deux sont inclus dans `main.py` avec `app.include_router(...)`. Maintenant, si demain on ajoute une route de type "suppression" ou "modification" sur les livres, il suffit de la mettre dans `router_admin` et la protection est automatique - plus besoin de se souvenir d'ajouter le `if`.

Pour `/stats`, une seule route, pas besoin d'un routeur entier : j'ai juste mis `dependencies=[Depends(verifier_cle_admin)]` directement dans le décorateur de la route.

### Ce qui n'est pas devenu une dépendance, et pourquoi

Je n'ai pas transformé en dépendance le calcul de `disponibles` (boucle qui compte les emprunts en cours pour un livre), ni les vérifications de pénalité/limite d'emprunts/disponibilité dans `emprunter_livre`. Deux raisons différentes :

- Le calcul de `disponibles` est utilisé dans une boucle sur *tous* les livres (`GET /livres`) et pour un livre unique (`GET /livres/{id}`). Une dépendance FastAPI est faite pour résoudre *un* paramètre de requête (un id, une clé...) en une valeur, pas pour être appelée manuellement dans une boucle sur toute une liste. Ça ne correspond pas à ce que `Depends` est fait pour faire.
- Les vérifications de pénalité, de limite d'emprunts et de disponibilité dans `emprunter_livre` n'étaient, en relisant l'étape 0, **pas dupliquées ailleurs dans le code** - elles n'apparaissent qu'une fois chacune. Le but des dépendances est d'éliminer les répétitions, pas de découper une fonction juste pour le principe. Je les ai laissées dans le corps de la route, mais réécrites pour utiliser les objets `membre`/`livre` déjà récupérés par les dépendances au lieu de refaire une recherche.

## Étape 4 - Prouver que rien n'est cassé

Pour avoir des résultats "avant" fiables (pas juste devinés en relisant le code), j'ai récupéré l'ancien `main.py` d'origine avec `git show 762b093:main.py` dans un dossier à part, je l'ai lancé sur un port différent, et j'ai tapé les mêmes requêtes dessus et sur le code actuel. Les deux serveurs tournaient avec des données fraîches (redémarrées), pour être sûre que les différences viennent bien du code et pas de données que j'aurais modifiées entre temps avec mes propres tests.

### Scénario 1 - POST /livres avec une catégorie invalide

Requête : `POST /livres?cle=secret-biblio` avec `categorie=magie` (avant : en query params, après : en JSON body, cf étape 1)

- **Avant** : `400` - `{"detail":"Catégorie inconnue"}`
- **Après** : `422` - message Pydantic détaillé listant les catégories valides (`roman`, `informatique`, `histoire`, `sciences`)
- Toujours bloqué, code et message différents mais justifiés (cf étape 1 : erreur de validation, autorisé à changer)

### Scénario 2 - POST /membres avec un email invalide

Requête : `POST /membres` avec `email=pasunemail`

- **Avant** : `400` - `{"detail":"Email invalide"}`
- **Après** : `422` - message Pydantic (`EmailStr`) expliquant précisément ce qui manque (le `@`)
- Toujours bloqué, validation plus précise qu'avant (l'ancien check `"@" in email and "." in email` aurait laissé passer un truc comme `"a@b.c"`)

### Scénario 3 - POST /livres avec une année dans le futur

Requête : `POST /livres?cle=secret-biblio` avec `annee=3000`

- **Avant** : `400` - `{"detail":"Année invalide"}`
- **Après** : `422` - message Pydantic qui contient tout de même le texte `"Année invalide"` (mon `field_validator` lève le même message, juste encapsulé dans le format d'erreur standard de Pydantic)
- Toujours bloqué, message métier conservé

### Scénario 4 - POST /livres avec une mauvaise clé admin

Requête : `POST /livres?cle=mauvaise`

- **Avant** : `401` - `{"detail":"Clé admin invalide"}`
- **Après** : `401` - `{"detail":"Clé admin invalide"}` - **identique au caractère près**
- Ce test est important : il prouve que remplacer le `if cle != CLE_ADMIN` recopié dans chaque fonction par une dépendance posée sur tout le routeur admin (étape 3) n'a rien changé du point de vue du client. C'est exactement ce que la règle n°1 du README demande.

### Scénario 5 - GET /livres/recherche?categorie=roman (cas de succès)

- **Avant** : `200` - liste des 3 livres de catégorie "roman" (Le Petit Prince, L'Étranger, 1984), sans le champ `disponibles`
- **Après** : `200` - même liste, dans le même ordre, toujours sans `disponibles`
- Réponse identique au caractère près. Je n'ai pas "corrigé" l'absence de `disponibles` sur cette route alors que je l'avais repérée comme bizarre à l'étape 1, exactement pour que ce test reste identique.

### Scénario 6 - PUT /livres/{idLivre} modification partielle (cas de succès)

Requête : `PUT /livres/L002` avec seulement `exemplaires=99` (pas les autres champs)

- **Avant** : `200` - `{"id":"L002", ..., "exemplaires":99}`, les autres champs (titre, auteur, année, catégorie) inchangés
- **Après** : `200` - exactement le même livre avec `exemplaires` à 99, les autres champs inchangés
- Prouve que le modèle `LivreUpdate` (étape 1, tous les champs optionnels) reproduit bien le comportement de modification partielle de l'ancien code, malgré le passage de paramètres en query string à un corps JSON.

### Bilan

Sur les 6 scénarios (4 cas d'erreur + 2 cas de succès), aucune régression de comportement métier : tout ce qui devait être bloqué l'est toujours, tout ce qui devait réussir réussit toujours avec les mêmes données. Les seuls changements sont les codes et messages de validation (scénarios 1 à 3), explicitement autorisés par le README à condition d'être justifiés - ce que j'ai fait à chaque fois.
