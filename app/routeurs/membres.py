from fastapi import APIRouter, HTTPException, Query
from app.config import CLE_ADMIN, LIMITE_PAR_DEFAUT, LIMITE_MAX
from app.data import MEMBRES
from app.modeles import MembreCreation, MembreReponse

routeur = APIRouter(prefix="/membres", tags=["membres"])


@routeur.get("", response_model=list[MembreReponse])
def lister_membres(cle: str, skip: int = Query(0, ge=0), limit: int = Query(LIMITE_PAR_DEFAUT, ge=1, le=LIMITE_MAX)):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    return MEMBRES[skip: skip + limit]


@routeur.get("/{idMembre}", response_model=MembreReponse)
def lister_membres_par_id(idMembre, cle):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    for membre in MEMBRES:
        if membre["id"] == idMembre:
            return membre
    raise HTTPException(status_code=404, detail=f"Membre {idMembre} introuvable")


@routeur.post("", response_model=MembreReponse)
def inscrire_membre(fiche: MembreCreation):
    for membre in MEMBRES:
        if membre["email"] == fiche.email:
            raise HTTPException(status_code=409, detail="Email déjà utilisé")
    membre = fiche.model_dump()
    membre["id"] = f"M{len(MEMBRES) + 1:03d}"
    membre["penalite"] = 0.0
    MEMBRES.append(membre)
    return membre
