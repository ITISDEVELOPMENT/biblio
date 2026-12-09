from fastapi import Depends, HTTPException, Query
from app.data import LIVRES, MEMBRES, EMPRUNTS
from app.config import CLE_ADMIN, LIMITE_DEFAUT, LIMITE_MAX, QUOTA_EMPRUNTS


def verifier_admin(cle: str):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")


def pagination(skip: int = Query(0, ge=0), limit: int = Query(LIMITE_DEFAUT, ge=1, le=LIMITE_MAX)):
    return {"skip": skip, "limit": limit}


def obtenir_membre_connecte(idMembre: str):
    for membre in MEMBRES:
        if membre["id"] == idMembre:
            return membre
    raise HTTPException(status_code=401, detail="Membre inconnu")


def obtenir_livre_ou_404(idLivre: str):
    for livre in LIVRES:
        if livre["id"] == idLivre:
            return livre
    raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")


def verifier_droit_emprunter(membre=Depends(obtenir_membre_connecte)):
    if membre["penalite"] > 0:
        raise HTTPException(status_code=403, detail="Pénalité impayée : emprunt refusé")
    maximum = QUOTA_EMPRUNTS[membre["type"]]
    nb = sum(1 for e in EMPRUNTS if e["idMembre"] == membre["id"] and e["date_retour"] is None)
    if nb >= maximum:
        raise HTTPException(status_code=403, detail=f"Limite de {maximum} emprunts atteinte")
    return membre

def compter_en_cours(id_livre: str) -> int:
    return sum(1 for e in EMPRUNTS if e["idLivre"] == id_livre and e["date_retour"] is None)