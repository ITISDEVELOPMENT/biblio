# ANALYSE - Refactoring de BiblioAPI

## Étape 1 - Décrire les données (Pydantic)

Les modèles sont dans `app/modeles.py`. Pour les livres j'en ai fait 4 :

- `LivreCreation` : pour créer, tout est obligatoire mais pas d'`id` (c'est le serveur qui le donne)
- `LivreModification` : pour modifier, tout est optionnel pour changer juste un champ, et pas d'`isbn`
- `LivreReponse` : ce qu'on renvoie, avec l'`id`
- `LivreDetailReponse` : pareil avec `disponibles` en plus, qui est calculé donc jamais envoyé par le client

Avec un seul modèle il aurait fallu tout mettre en optionnel, et je perdais la validation à la création.

Ce qui change pour l'utilisateur :
- les données de création / modification passent dans le body en JSON et plus dans l'URL (les URL restent les mêmes)
- les erreurs de validation renvoient une 422 au lieu d'une 400, c'est le code standard de FastAPI et on voit toutes les erreurs d'un coup
- l'email est un peu plus strict, le `.` doit être après le `@`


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


## Étape 4 - Prouver que rien n'est cassé

J'ai testé les mêmes requêtes sur le `main.py` d'origine et sur la version refactorisée. Avant, les données du POST /livres passaient dans l'URL, après elles sont dans le body en JSON.

| # | Requête | Avant | Après |
|---|---|---|---|
| 1 | GET /livres/L001 | 200, le livre avec `disponibles: 2` | 200, pareil |
| 2 | POST /emprunts?idMembre=M004&idLivre=L004 | 200, emprunt E006 avec retour prévu dans 14 jours | 200, pareil |
| 3 | POST /livres?cle=secret-biblio avec `categorie: "bd"` | 400 "Catégorie inconnue" | 422, Pydantic donne la liste des catégories possibles |
| 4 | GET /livres?limit=51 | 400 "limit doit être entre 1 et 50" | 422 "Input should be less than or equal to 50" |
| 5 | DELETE /livres/L001?cle=secret-biblio | 409 "Ce livre est actuellement emprunté" | 409, pareil |
| 6 | POST /emprunts/E002/retour?idMembre=M003 | 403 "Cet emprunt n'est pas le vôtre" | 403, pareil |
| 7 | GET /stats?cle=mauvaise | 401 "Clé admin invalide" | 401, pareil |

Les seules différences sont les 400 qui deviennent des 422 sur les erreurs de validation (tests 3 et 4), c'est voulu depuis l'étape 1. Tout le reste répond pareil.
