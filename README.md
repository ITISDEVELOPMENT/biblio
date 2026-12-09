# TP – Refactoring de BiblioAPI

**Durée : 2 heures**  ·  **Module : Backend Python avec FastAPI**  ·  **Travail individuel**

## Contexte

Une bibliothèque universitaire vous confie son API. Elle **fonctionne**, mais son unique développeur a tout écrit dans `main.py` avant de partir. Personne n'ose plus la modifier.

Votre mission : rendre ce code **maintenable** sans changer son comportement pour les utilisateurs.

> Vous êtes évalués sur **votre capacité à expliquer vos choix**, pas seulement sur le code rendu (voir « Évaluation »).

---

## Démarrage

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Documentation interactive : **http://127.0.0.1:8000/docs**

| Paramètre | Valeur | Rôle |
|---|---|---|
| `cle` | `secret-biblio` | Accès administrateur |
| `idMembre` | identifiant d'un membre (`M001`, `M002`…) | Membre connecté |

---

## Règles du TP

1. **Le comportement ne change pas.** Les URL restent les mêmes. Seuls les codes de statut et les messages d'erreur de validation peuvent évoluer, si vous savez justifier pourquoi.
2. **Git obligatoire.** Forkez (ou clonez) ce dépôt avant de toucher au code, puis **commitez après chaque étape**, avec un message qui explique *pourquoi* vous avez fait ce changement. Un rendu en un seul commit ne sera pas évalué.
3. **Vous devez pouvoir expliquer chaque ligne** de votre rendu. Une ligne que vous ne savez pas expliquer à l'oral compte comme une ligne non écrite.

---

## Étape 0 — Observer avant de toucher · *dans `ANALYSE.md`*

Lisez `main.py` en entier et testez l'API dans `/docs`. Répondez ensuite **avec vos propres mots** :

1. Quelles **ressources** (entités métier) manipule cette API ? Pour chacune, quelles routes la concernent ?

Il y a 3 ressources que manipule l'api : LIVRES, MEMBRES et EMPREUNTS.
Il y a également "stats" mais celle ci c'est pas une entité. elle sert surtout de calcul grace a GET /stats

- LIVRE : GET /livres , GET /livres/recherche, GET /livres/{idLivre} , POST /livres , PUT /livres/{idLivre} , DELETE /livres/{idLivre} 

- MEMBRES : GET /memebres, GET /membres/{idMembre}, POST /membres

- EMPRUNTS: GET /emprunts/moi, POST /emprunts, POST /emprunts/{idEmprunts}/retour



2. Relevez **au moins 4 morceaux de code qui se répètent** d'une route à l'autre. Pour chacun, donnez les numéros de lignes où il apparaît.

Il y a pas mal de code copié-collé d'une route à l'autre :

- Vérification de la clé admin :
```python
if cle != CLE_ADMIN:
    raise HTTPException(status_code=401, detail="Clé admin invalide")
```
lignes 91-92, 116-117, 145-146, 163-164, 174-175, 295-296

- Recherche du membre connecté (401 si il existe pas) :
```python
membre_trouve = None
for membre in MEMBRES:
    if membre["id"] == idMembre:
        membre_trouve = membre
if membre_trouve is None:
    raise HTTPException(status_code=401, detail="Membre inconnu")
```
lignes 206-211, 221-226, 265-270

- Recherche d'un livre par son id (404 si il existe pas) :
```python
livre_trouve = None
for livre in LIVRES:
    if livre["id"] == idLivre:
        livre_trouve = livre
if livre_trouve is None:
    raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")
```
lignes 118-123, 147-152, 227-232, et presque pareil en 79-86 (sauf que le return est dans la boucle)

- Comptage des emprunts en cours d'un livre :
```python
en_cours = 0
for emprunt in EMPRUNTS:
    if emprunt["idLivre"] == idLivre and emprunt["date_retour"] is None:
        en_cours = en_cours + 1
```
lignes 55-58, 81-84, 245-248, et la même condition en 153-155 pour bloquer la suppression


3. Où se trouve la **validation des données** reçues ? Quels problèmes cela pose-t-il ? Que se psse-t-il si on envoie `"exemplaires": "trois"` ?

La validation est faite à la main avec des `if` au début de chaque route.

Les problèmes :
- les mêmes vérifs sont recopiées dans plusieurs routes, donc si on en change une et qu'on oublie l'autre ça peut casser (ex : on ajoute une catégorie ligne 97 mais pas ligne 126, on peut créer le livre mais pas le modifier)
- les erreurs sont pas cohérentes : 400 pour nos `if`, 422 pour FastAPI
- on voit qu'une erreur à la fois
- /docs ne montre pas les règles (ex : les catégories possibles)

Si on envoie `"exemplaires": "trois"` : exemplaires est typé `int` (ligne 90) donc c'est FastAPI qui bloque direct avec une 422. Par contre si on envoie 0 c'est le `if` qui répond avec une 400. Donc 2 erreurs différentes pour le même champ.
Et vu que les données passent dans l'URL et pas en JSON, si on met `{"exemplaires": "trois"}` dans le body ça sert à rien, on a juste une 422 "Field required".


4. Relevez les **valeurs écrites en dur** (nombres, chaînes) qui représentent des règles de la bibliothèque. Que faudrait-il modifier si la bibliothèque passait à 21 jours d'emprunt ?

Les valeurs en dur :
- `"secret-biblio"` : clé admin 
- `10` et `50` : taille de page par default
- `["roman", "informatique", "histoire", "sciences"]` : catégories
- `["etudiant", "enseignant"]` : types de membre
- `3` et `5` : nombre max d'emprunts/etudiant
- `14` : durée d'un emprunt en jours
- `0.5` : pénalité par jour de retard
- `> 0` : la moindre pénalité bloque un emprunt
- `5` : taille du top livres pour les stats
- `"L"`, `"M"`, `"E"` +  3 chiffres pour les id.

Pour passer à 21 jours il faut changer `timedelta(days=14)` ligne 256. Le souci c'est que le 14 est écrit en dur sans nom, donc faut le chercher dans tout le fichier. Les données de test (lignes 32-36) sont aussi calculées sur 14 jours. Le mieux serait d'avoir une constante genre `DUREE_EMPRUNT_JOURS` à un seul endroit.


5. Quelles routes sont **protégées** ? Comment la protection est-elle faite ? Qu'arrive-t-il si l'on oublie de la recopier dans une nouvelle route ?

Routes protégées par la clé admin (`cle`) : POST /livres, PUT /livres/{idLivre}, DELETE /livres/{idLivre}, GET /membres, GET /membres/{idMembre}, GET /stats

Routes réservées à un membre (`idMembre`) : GET /emprunts/moi, POST /emprunts, POST /emprunts/{idEmprunt}/retour

Routes publiques : GET /livres, GET /livres/recherche, GET /livres/{idLivre} et POST /membres (logique, faut bien pouvoir s'inscrire sans compte)

La protection c'est juste un `if` copié-collé au début de chaque route. La clé est dans l'URL donc on peut la retrouver dans l'historique ou les logs, et elle est écrite en clair dans le code (ligne 6). Pour les membres c'est pas vraiment sécurisé non plus, les id sont M001, M002... donc n'importe qui peut se faire passer pour un autre.

Si on oublie de recopier le `if` dans une nouvelle route, elle est accessible par tout le monde et rien ne prévient. Je corrigerai ça à l'étape 3 avec une dépendance sur tout un groupe de routes.

## Étape 1 — Décrire les données (Pydantic)

Le code reçoit et renvoie des dictionnaires « libres » et vérifie leur contenu à la main.

**Objectif :** que FastAPI connaisse la forme exacte des données en entrée **et** en sortie, et qu'il les valide automatiquement.

- C'est à vous de décider **combien de modèles** il faut par ressource. Demandez-vous : les données envoyées pour **créer** un livre sont-elles les mêmes que celles pour le **modifier**, ou que celles **renvoyées** ?
- Toutes les règles de validation actuellement écrites à la main doivent être exprimées dans vos modèles. Aucune ne doit disparaître.
- Les valeurs qui n'acceptent qu'une liste fermée de choix doivent être typées comme telles.

📝 *Dans `ANALYSE.md` :* justifiez le nombre de modèles choisi pour **une** ressource.

---

## Étape 2 — Découper l'application (≈ 30 min)

**Objectif :** qu'un développeur qui doit corriger un bug sur les emprunts sache **immédiatement quel fichier ouvrir**.

- Proposez une **arborescence de projet** et dessinez-la dans `ANALYSE.md` **avant** de la créer.
- Le point d'entrée de l'application ne doit plus contenir aucune logique de route.
- Les règles de la bibliothèque doivent pouvoir être modifiées **à un seul endroit**.
- Pensez à l'organisation de `/docs` : un utilisateur doit y retrouver facilement les routes d'une même ressource.

📝 *Dans `ANALYSE.md` :* expliquez **un** problème que vous avez rencontré pendant le découpage et comment vous l'avez résolu.

---

## Étape 3 — Supprimer les répétitions avec l'injection de dépendances (≈ 30 min)

Reprenez la liste des répétitions de l'étape 0 (question 2).

**Objectif :** chaque répétition doit être remplacée par une **dépendance FastAPI** (`Depends`).

- Identifiez vous-même les dépendances nécessaires. Il en faut **au moins 5**.
- **Au moins une** de vos dépendances doit **utiliser une autre dépendance**.
- **Au moins une** protection doit être appliquée à un **groupe de routes entier**, et non route par route.

📝 *Dans `ANALYSE.md` :* faites un tableau **« répétition relevée à l'étape 0 → dépendance créée → routes qui l'utilisent »**.

---

## Étape 4 — Prouver que rien n'est cassé (≈ 10 min)

Rédigez **vous-même** au moins 6 scénarios de test, dont **au moins 4 cas d'erreur**, et vérifiez-les dans `/docs`, ou avec `pytest` en bonus.

Pour chaque scénario, notez : la requête, le résultat obtenu **avant** refactoring et le résultat obtenu **après**.

---

## Livrables

- Le dépôt Git avec **un commit par étape au minimum**
- `ANALYSE.md` complété (étapes 0 à 4)

## Évaluation

| Critère | Points |
|---|---|
| Analyse de l'étape 0 (précise, avec numéros de lignes) | 4 |
| Modèles : validation complète, choix justifiés | 4 |
| Découpage : arborescence cohérente, point d'entrée minimal | 3 |
| Dépendances : répétitions supprimées, chaînage, protection de groupe | 4 |
| Scénarios de test avant/après | 2 |
| **Oral de 5 min : explication de votre code + modification en direct** | 3 |
| **Total** | **20** |

> ⚠️ **L'oral compte.** En fin de séance, on vous demandera d'expliquer une partie de votre code, puis de faire **une petite évolution en direct** dans votre projet, sans IA.
> Un code bien structuré rend cette évolution facile. Un code que vous n'avez pas écrit vous-même la rend très difficile.
