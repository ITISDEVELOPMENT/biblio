## Étape 0 – Observation

**1. Liste des routes**
- Livre : GET /livres, GET /livres/recherche, GET /livres/{idLivre}, POST /livres, PUT /livres/{idLivre}, DELETE /livres/{idLivre}
- Membre : GET /membres, GET /membres/{idMembre}, POST /membres
- Emprunt : GET /emprunts/moi, POST /emprunts, POST /emprunts/{idEmprunt}/retour

**2. Répétition de code**
- Vérification de la clé admin : l.91, 116, 145, 163, 174, 295
- Recherche du membre (401 si inconnu) : l.206-211, 221-226, 265-270
- Recherche du livre (404 si inconnu) : l.118-123, 147-152, 227-232
- Calcul des exemplaires en cours : l.55-58, 81-84, 245-248

**3. Validation des données** 
Elle est écrite à la main avec dans chaque route (l.93-100, 124-129, 184-190), donc en doublons et mis en vrac. 
Avec "exemplaires": "trois", On tombe sur une erreur 422 car le paramètre est de type int (l.90).

**4. Valeurs en dur**
- timedelta(days=14) (l.256),
- max_emprunts = 3; 5 (l.240, 242), 
- penalite = retard * 0.5 (l.285), 
- if len(isbn) != 13: (l.93), 
- if categorie not in ["roman", "informatique", "histoire", "sciences"]: (l.97, 126), 
- if type not in ["etudiant", "enseignant"]: (l.186). 

Pour passre à 21 jours il faut changer la date de retour prévue, soit il faudrait juste passer le "date_retour_prevue": str(date.today() + timedelta(days=14)) à days=21 à la ligne 256

**5. Protection**
POST/PUT/DELETE /livres, GET /membres, GET /membres/{id} et GET /stats sont toutes des routes protéger. La vérification est recopiée à la main dans chaque route. Si on l'oubliait dans de nouvelles routes, elles serait publique et sans aucune erreur.



## Étape 1 – Modèles

**Ressource Livre**
- LivreCreation : tous les champs sont obligatoires, sans id (généré par le serveur).
- LivreModification : tous les champs sont optionnel et il n'y a pas d'isbn.
- LivreReponse : qui est renvoyé, avec l'id.
- LivreDetail : LivreReponse + disponibles, uniquement pour GET /livres et GET /livres/{id}.

Les règles écrites à la main sont maintenant des contraintes du modèle. Les données passent en corps JSON, et les erreurs de validation renvoient bien 422 au lieu de 400.


## Étape 2 – Découpage

biblio/
├── main.py             
├── app/
│   ├── __init__.py
│   ├── config.py        # variable
│   ├── data.py          # données en mémoire
│   ├── modeles.py       # modèles Pydantic
│   ├── dependances.py   # dépendances FastAPI
│   └── routeurs/
│       ├── __init__.py
│       ├── accueil.py   # GET /
│       ├── livres.py    # /livres
│       ├── membres.py   # /membres
│       ├── emprunts.py  # /emprunts
│       └── stats.py     # /stats

Il y avait un bug sur les emprunts quand on ouvre routeurs/emprunts.py. Juste une règle à changer dans config.py.


## Étape 3 – Dépendances

| Répétition (étape 0) | Dépendance créée | Routes qui l'utilisent |
|---|---|---|
| Clé admin | verifier_admin | POST/PUT/DELETE /livres, GET /membres, GET /membres/{id}, tout /stats (au niveau du routeur) |
| Recherche du membre (401) | obtenir_membre_connecte | /emprunts/moi, retour |
| Recherche du livre (404) | obtenir_livre_ou_404 | PUT, DELETE, GET /livres/{id}, POST /emprunts |
| skip / limit | pagination | GET /livres, GET /membres |
| Pénalité et quota | verifier_droit_emprunter (utilise obtenir_membre_connecte) | POST /emprunts |


## Étape 4 – Scénarios de test

| # | Requête | Avant | Après |
|---|---|---|---|
| 1 | GET /livres/L001 | 200, livre + disponibles | 200, identique |
| 2 | POST /emprunts?idMembre=M001&idLivre=L002 | 200, emprunt créé (retour prévu à +14 jours) | 200, identique |
| 3 | GET /livres/L999 | 404 " Livre L999 introuvable " | 404, identique |
| 4 | POST /emprunts?idMembre=M002&idLivre=L002 (pénalité impayée) | 403 " Pénalité impayée : emprunt refusé " | 403, identique |
| 5 | GET /livres?limit=100 | 400 " limit doit être entre 1 et 50 " | 422, " Input should be less than or equal to 50 " |
| 6 | POST /livres (ISBN de 3 caractères) | 400 " L'ISBN doit faire 13 caractères " | 422, " String should have at least 13 characters " |

Les cas 5 et 6 passent de 400 à 422 : la validation est faite par FastAPI/Pydantic, qui renvoie 422 par convention, et la règle reste appliquée. Pour le cas 6, la requête passe de paramètres d'URL à un corps JSON.









