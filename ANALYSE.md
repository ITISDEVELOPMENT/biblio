# ANALYSE - Refactoring de BiblioAPI

## Étape 1 - Décrire les données (Pydantic)

Les modèles sont dans `modeles.py`.

### Nombre de modèles pour la ressource Livre

J'ai fait 4 modèles pour les livres, parce que les données ne sont pas les mêmes selon ce qu'on fait :

- `LivreCreation` : ce qu'on envoie pour créer un livre. Tous les champs sont obligatoires mais il y a pas d'`id`, c'est le serveur qui le donne.
- `LivreModification` : ce qu'on envoie pour modifier un livre. Tout est optionnel pour pouvoir changer juste un champ (ex : juste le titre), et il y a pas d'`isbn` parce que l'ancienne route ne permettait pas de le modifier.
- `LivreReponse` : ce que l'API renvoie, donc avec l'`id` en plus.
- `LivreDetailReponse` : pareil mais avec `disponibles` en plus. C'est un champ calculé (exemplaires - emprunts en cours), le client doit jamais l'envoyer, donc il est que dans la réponse.

Si j'avais fait un seul modèle, j'aurais dû tout mettre en optionnel pour que ça marche dans tous les cas, et j'aurais perdu la validation à la création.

### Où sont passées les règles de validation

- isbn de 13 caractères : `Field(min_length=13, max_length=13)`
- année pas dans le futur : `Field(le=date.today().year)`
- `exemplaires >= 1` : `Field(ge=1)`
- catégorie : `Enum` `Categorie`
- type de membre : `Enum` `TypeMembre`
- email : `Field(pattern=...)`
- `skip` et `limit` : `Query(ge=0)` et `Query(ge=1, le=50)`

### Ce qui change pour l'utilisateur

- Les données pour créer / modifier un livre et inscrire un membre passent maintenant dans le body en JSON et plus dans l'URL. Les URL restent les mêmes.
- Les erreurs de validation renvoient une 422 au lieu d'une 400. C'est le code standard de FastAPI quand les données reçues sont pas valides, et le message liste toutes les erreurs d'un coup au lieu d'une seule.
- L'email est un peu plus strict : le `.` doit être après le `@` (avant `"@."` passait).



## Étape 2 - Découper l'application

Voici l'arborescence que je vais mettre en place :

```
biblio/
├── app/
│   ├── __init__.py
│   ├── main.py          # crée l'app et ajoute les routeurs, pas de routes dedans
│   ├── config.py        # les règles de la bibliothèque (durée d'emprunt, pénalité...)
│   ├── data.py          # les données en mémoire (LIVRES, MEMBRES, EMPRUNTS)
│   ├── modeles.py       # les modèles Pydantic
│   └── routeurs/
│       ├── __init__.py
│       ├── livres.py
│       ├── membres.py
│       ├── emprunts.py
│       └── stats.py
├── ANALYSE.md
├── README.md
└── requirements.txt
```

J'ai fait un fichier par ressource dans `routeurs/`, comme ça si il y a un bug sur les emprunts on sait direct qu'il faut ouvrir `emprunts.py`. Et toutes les règles sont dans `config.py` pour pouvoir les changer à un seul endroit.

Problème rencontré : en déplaçant les routes des livres dans `livres.py`, il faut garder `/livres/recherche` avant `/livres/{idLivre}`. FastAPI prend la première route qui correspond, donc si `/{idLivre}` est déclarée avant, "recherche" est pris pour un id et on a une 404 "Livre recherche introuvable". J'ai donc gardé le même ordre que dans l'ancien `main.py`.


## Étape 3 - Supprimer les répétitions avec l'injection de dépendances

Les dépendances sont dans `app/dependances.py`.

| Répétition relevée à l'étape 0 | Dépendance créée | Routes qui l'utilisent |
|---|---|---|
| Vérification de la clé admin | `verifier_admin` | POST, PUT, DELETE /livres, GET /membres, GET /membres/{idMembre}, et tout le routeur /stats |
| Recherche du membre connecté (401) | `obtenir_membre_connecte` | GET /emprunts/moi, POST /emprunts, POST /emprunts/{idEmprunt}/retour |
| Recherche d'un livre par son id (404) | `obtenir_livre_ou_404` | GET, PUT, DELETE /livres/{idLivre}, POST /emprunts |
| Vérification de skip / limit | `pagination` | GET /livres, GET /membres |
| Recherche d'un membre par son id (404) | `obtenir_membre_ou_404` | GET /membres/{idMembre} |
| Recherche d'un emprunt + vérif que c'est celui du membre | `obtenir_emprunt_ou_404` et `obtenir_emprunt_du_membre` | POST /emprunts/{idEmprunt}/retour |

`obtenir_emprunt_du_membre` utilise 2 autres dépendances (`obtenir_membre_connecte` et `obtenir_emprunt_ou_404`), puis vérifie que l'emprunt appartient bien au membre.

La protection admin est mise sur tout le routeur `/stats` avec `APIRouter(..., dependencies=[Depends(verifier_admin)])`, donc si j'ajoute une nouvelle route de stats elle est protégée direct, je peux pas oublier.

Le comptage des emprunts en cours d'un livre n'est pas une dépendance parce qu'il ne dépend pas de la requête, c'est juste un calcul. J'en ai fait une fonction `compter_emprunts_en_cours` dans `data.py`.
