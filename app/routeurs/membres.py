from fastapi import APIRouter, HTTPException, Depends
from app.data import MEMBRES
from app.modeles import MembreCreation, MembreReponse
from app.dependances import verifier_admin, pagination, obtenir_membre_ou_404

routeur = APIRouter(prefix="/membres", tags=["membres"])


@routeur.get("", response_model=list[MembreReponse], dependencies=[Depends(verifier_admin)])
def lister_membres(page: dict = Depends(pagination)):
    return MEMBRES[page["skip"]: page["skip"] + page["limit"]]


@routeur.get("/{idMembre}", response_model=MembreReponse, dependencies=[Depends(verifier_admin)])
def lister_membres_par_id(membre: dict = Depends(obtenir_membre_ou_404)):
    return membre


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
