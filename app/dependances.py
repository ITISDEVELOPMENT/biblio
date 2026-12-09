from fastapi import HTTPException, Depends, Query
from app.config import CLE_ADMIN, LIMITE_PAR_DEFAUT, LIMITE_MAX
from app.data import LIVRES, MEMBRES, EMPRUNTS, chercher


def verifier_admin(cle: str):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")


def pagination(skip: int = Query(0, ge=0), limit: int = Query(LIMITE_PAR_DEFAUT, ge=1, le=LIMITE_MAX)) -> dict:
    return {"skip": skip, "limit": limit}


def obtenir_livre_ou_404(idLivre: str) -> dict:
    livre = chercher(LIVRES, idLivre)
    if livre is None:
        raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")
    return livre


def obtenir_membre_ou_404(idMembre: str) -> dict:
    membre = chercher(MEMBRES, idMembre)
    if membre is None:
        raise HTTPException(status_code=404, detail=f"Membre {idMembre} introuvable")
    return membre


def obtenir_membre_connecte(idMembre: str) -> dict:
    membre = chercher(MEMBRES, idMembre)
    if membre is None:
        raise HTTPException(status_code=401, detail="Membre inconnu")
    return membre


def obtenir_emprunt_ou_404(idEmprunt: str) -> dict:
    emprunt = chercher(EMPRUNTS, idEmprunt)
    if emprunt is None:
        raise HTTPException(status_code=404, detail=f"Emprunt {idEmprunt} introuvable")
    return emprunt


def obtenir_emprunt_du_membre(membre: dict = Depends(obtenir_membre_connecte), emprunt: dict = Depends(obtenir_emprunt_ou_404)) -> dict:
    if emprunt["idMembre"] != membre["id"]:
        raise HTTPException(status_code=403, detail="Cet emprunt n'est pas le vôtre")
    return emprunt
