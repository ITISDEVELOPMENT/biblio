from fastapi import APIRouter, HTTPException, Query

from app.constantes import CLE_ADMIN
from app.donnees import MEMBRES, trouver_membre
from app.modeles import MembreCreation, MembreReponse

routeur = APIRouter(prefix="/membres", tags=["membres"])


@routeur.get("", response_model=list[MembreReponse])
def lister_membres(cle: str, skip: int = Query(default=0, ge=0), limit: int = Query(default=10, ge=1, le=50)):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    return MEMBRES[skip: skip + limit]


@routeur.get("/{idMembre}", response_model=MembreReponse)
def lister_membres_par_id(idMembre, cle):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    membre = trouver_membre(idMembre)
    if membre is None:
        raise HTTPException(status_code=404, detail=f"Membre {idMembre} introuvable")
    return membre


@routeur.post("", response_model=MembreReponse)
def inscrire_membre(fiche: MembreCreation):
    for membre in MEMBRES:
        if membre["email"] == fiche.email:
            raise HTTPException(status_code=409, detail="Email déjà utilisé")
    membre = {
        "id": f"M{len(MEMBRES) + 1:03d}",
        **fiche.model_dump(mode="json"),
        "penalite": 0.0,
    }
    MEMBRES.append(membre)
    return membre
