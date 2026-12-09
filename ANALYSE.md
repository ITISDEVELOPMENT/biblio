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

