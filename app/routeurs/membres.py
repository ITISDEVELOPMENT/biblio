from fastapi import APIRouter, Depends, HTTPException
from app.data import MEMBRES
from app.modeles import MembreCreation, MembreReponse
from app.dependances import verifier_admin, pagination

routeur = APIRouter(prefix="/membres", tags=["membres"])


@routeur.get("", response_model=list[MembreReponse], dependencies=[Depends(verifier_admin)])
def lister_membres(page=Depends(pagination)):
    return MEMBRES[page["skip"]: page["skip"] + page["limit"]]


@routeur.get("/{idMembre}", response_model=MembreReponse, dependencies=[Depends(verifier_admin)])
def lister_membres_par_id(idMembre: str):
    for membre in MEMBRES:
        if membre["id"] == idMembre:
            return membre
    raise HTTPException(status_code=404, detail=f"Membre {idMembre} introuvable")


@routeur.post("", response_model=MembreReponse)
def inscrire_membre(fiche: MembreCreation):
    for membre in MEMBRES:
        if membre["email"] == fiche.email:
            raise HTTPException(status_code=409, detail="Email déjà utilisé")
    membre = {"id": f"M{len(MEMBRES) + 1:03d}", **fiche.model_dump(mode="json"), "penalite": 0.0}
    MEMBRES.append(membre)
    return membre