from fastapi import Depends, HTTPException

from data import LIVRES, MEMBRES, EMPRUNTS, CLE_ADMIN
from modeles import EmpruntCreate

# Chaque fonction ici remplace une boucle "chercher X par id" ou une
# vérification qui était copiée-collée dans plusieurs routes à l'étape 0.
# Voir le tableau dans ANALYSE.md étape 3 pour la correspondance complète.


def verifier_cle_admin(cle: str) -> None:
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")


def obtenir_livre_existant(idLivre: str) -> dict:
    for livre in LIVRES:
        if livre["id"] == idLivre:
            return livre
    raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")


def obtenir_livre_de_la_demande(emprunt: EmpruntCreate) -> dict:
    for livre in LIVRES:
        if livre["id"] == emprunt.idLivre:
            return livre
    raise HTTPException(status_code=404, detail=f"Livre {emprunt.idLivre} introuvable")


def membre_identifie(idMembre: str) -> dict:
    for membre in MEMBRES:
        if membre["id"] == idMembre:
            return membre
    raise HTTPException(status_code=401, detail="Membre inconnu")


def obtenir_membre_de_la_demande(emprunt: EmpruntCreate) -> dict:
    for membre in MEMBRES:
        if membre["id"] == emprunt.idMembre:
            return membre
    raise HTTPException(status_code=401, detail="Membre inconnu")


# Celle-ci chaine membre_identifie : elle en a besoin pour vérifier que
# l'emprunt demandé appartient bien au membre qui fait la demande de retour.
def recuperer_emprunt_du_membre(idEmprunt: str, membre: dict = Depends(membre_identifie)) -> dict:
    emprunt_trouve = None
    for emprunt in EMPRUNTS:
        if emprunt["id"] == idEmprunt:
            emprunt_trouve = emprunt
    if emprunt_trouve is None:
        raise HTTPException(status_code=404, detail=f"Emprunt {idEmprunt} introuvable")
    if emprunt_trouve["idMembre"] != membre["id"]:
        raise HTTPException(status_code=403, detail="Cet emprunt n'est pas le vôtre")
    return emprunt_trouve
