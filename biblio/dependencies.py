"""Dépendances FastAPI (Depends) : tout ce qui se répétait d'une route à l'autre.

Chaque dépendance lit un paramètre de la requête, le vérifie, et soit
renvoie l'objet trouvé, soit lève l'erreur HTTP adaptée.
"""
from dataclasses import dataclass

from fastapi import Depends, HTTPException, Query

from biblio.config import (
    CLE_ADMIN,
    MAX_EMPRUNTS,
    PAGINATION_LIMIT_DEFAUT,
    PAGINATION_LIMIT_MAX,
    TypeMembre,
)
from biblio.services.emprunts import nb_emprunts_en_cours_du_membre, trouver_emprunt
from biblio.services.livres import trouver_livre
from biblio.services.membres import trouver_membre


# 1) Protection administrateur ------------------------------------------------
def verifier_cle_admin(cle: str = Query(description="Clé administrateur")) -> None:
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")


# 2) Pagination ---------------------------------------------------------------
@dataclass
class Pagination:
    skip: int
    limit: int

    def appliquer(self, elements: list) -> list:
        return elements[self.skip: self.skip + self.limit]


def pagination(
    skip: int = Query(0, ge=0),
    limit: int = Query(PAGINATION_LIMIT_DEFAUT, ge=1, le=PAGINATION_LIMIT_MAX),
) -> Pagination:
    return Pagination(skip=skip, limit=limit)


# 3) Livre existant -----------------------------------------------------------
# Le paramètre s'appelle idLivre : FastAPI le lit dans le chemin s'il y est
# (/livres/{idLivre}), sinon dans la query string (POST /emprunts?idLivre=...).
def livre_existant(idLivre: str) -> dict:
    livre = trouver_livre(idLivre)
    if livre is None:
        raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")
    return livre


# 4) Membre connecté ----------------------------------------------------------
def membre_connecte(idMembre: str = Query(description="Identifiant du membre connecté")) -> dict:
    membre = trouver_membre(idMembre)
    if membre is None:
        raise HTTPException(status_code=401, detail="Membre inconnu")
    return membre


# 5) Membre autorisé à emprunter (utilise la dépendance 4) --------------------
def membre_autorise_a_emprunter(membre: dict = Depends(membre_connecte)) -> dict:
    if membre["penalite"] > 0:
        raise HTTPException(status_code=403, detail="Pénalité impayée : emprunt refusé")
    max_emprunts = MAX_EMPRUNTS[TypeMembre(membre["type"])]
    if nb_emprunts_en_cours_du_membre(membre["id"]) >= max_emprunts:
        raise HTTPException(status_code=403, detail=f"Limite de {max_emprunts} emprunts atteinte")
    return membre


# 6) Emprunt appartenant au membre connecté (utilise la dépendance 4) ----------
def emprunt_du_membre(idEmprunt: str, membre: dict = Depends(membre_connecte)) -> dict:
    emprunt = trouver_emprunt(idEmprunt)
    if emprunt is None:
        raise HTTPException(status_code=404, detail=f"Emprunt {idEmprunt} introuvable")
    if emprunt["idMembre"] != membre["id"]:
        raise HTTPException(status_code=403, detail="Cet emprunt n'est pas le vôtre")
    return emprunt
