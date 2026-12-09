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
uvicorn main:app --reload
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

## Étape 0 — Observer avant de toucher (20 min) · *sur papier ou dans `ANALYSE.md`*

Lisez `main.py` en entier et testez l'API dans `/docs`. Répondez ensuite **avec vos propres mots** :

1. Quelles **ressources** (entités métier) manipule cette API ? Pour chacune, quelles routes la concernent ?
2. Relevez **au moins 4 morceaux de code qui se répètent** d'une route à l'autre. Pour chacun, donnez les numéros de lignes où il apparaît.
3. Où se trouve la **validation des données** reçues ? Quels problèmes cela pose-t-il ? Que se passe-t-il si on envoie `"exemplaires": "trois"` ?
4. Relevez les **valeurs écrites en dur** (nombres, chaînes) qui représentent des règles de la bibliothèque. Que faudrait-il modifier si la bibliothèque passait à 21 jours d'emprunt ?
5. Quelles routes sont **protégées** ? Comment la protection est-elle faite ? Qu'arrive-t-il si l'on oublie de la recopier dans une nouvelle route ?

> Cette analyse guide tout le reste : chaque modification que vous ferez ensuite doit répondre à un problème que vous avez relevé ici.

---

## Étape 1 — Décrire les données (≈ 30 min)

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
