# Comment déposer le TP sur GitHub (sans terminal)

Ce dossier contient 5 sous-dossiers : `etape0` … `etape4`.
Chaque dossier = **1 commit**. On les dépose **dans l'ordre**, en ÉCRASANT les fichiers existants.

## 1. Avoir sa propre copie du dépôt (fork)
1. Ouvrir https://github.com/ITISDEVELOPMENT/biblio (connecté à votre compte).
2. En haut à droite, cliquer **Fork** → **Create fork**.
   Vous arrivez sur `https://github.com/VOTRE-PSEUDO/biblio`.

## 2. Créer la branche
1. Sur VOTRE fork, en haut à gauche de la liste des fichiers, cliquer sur le bouton **`main`** (menu des branches).
2. Taper le nom de la branche, par ex. `refactoring`.
3. Cliquer **Create branch refactoring from main**.
4. Vérifier que le bouton affiche maintenant **`refactoring`** (sinon, le resélectionner) avant chaque dépôt.

## 3. Déposer les 5 étapes (une à la fois, dans l'ordre)
Pour chaque étape N = 0, 1, 2, 3, 4 :
1. Sur votre fork, branche `refactoring` sélectionnée, cliquer **Add file** → **Upload files**.
2. Ouvrir le dossier `etapeN` sur votre ordinateur, **sélectionner TOUT son contenu** (fichiers ET dossiers, pas le dossier `etapeN` lui-même) et le **glisser-déposer** dans la page.
   (Utiliser Chrome, Edge ou Firefox : le glisser-déposer garde les sous-dossiers.)
3. En bas, dans « Commit changes », coller le message ci-dessous.
4. Cocher **Commit directly to the `refactoring` branch**, puis **Commit changes**.

| Étape | Message de commit |
|---|---|
| 0 | `Étape 0 : analyse du code existant dans ANALYSE.md avant toute modification, pour savoir quoi corriger et pourquoi` |
| 1 | `Étape 1 : modèles Pydantic pour que FastAPI valide et documente automatiquement les données (fin des if de validation manuels)` |
| 2 | `Étape 2 : découpage en routers/models/services/config pour savoir immédiatement quel fichier ouvrir ; règles centralisées dans config.py` |
| 3 | `Étape 3 : dépendances FastAPI (Depends) pour supprimer les vérifications copiées-collées et protéger des groupes de routes entiers` |
| 4 | `Étape 4 : scénarios de test avant/après et tests pytest pour prouver que le comportement n'a pas changé` |

## 4. Vérifier
- Cliquer sur **commits** (horloge en haut de la liste des fichiers) : vous devez voir vos 5 commits sur la branche `refactoring`.
- Le dossier `biblio/` doit contenir `models/`, `routers/`, `services/`, `config.py`, `data.py`, `dependencies.py`.

## 5. (Si le prof le demande) Pull request
Bandeau jaune « refactoring had recent pushes » → **Compare & pull request** → **Create pull request**.
