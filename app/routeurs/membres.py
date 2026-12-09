from fastapi import APIRouter, Depends, HTTPException

from app.dependances import obtenir_membre_ou_404, pagination, verifier_admin
from app.donnees import MEMBRES
from app.modeles import MembreCreation, MembreReponse

# Routes publiques (inscription ouverte à tous)
routeur = APIRouter(prefix="/membres", tags=["membres"])

# Routes admin : la garde s'applique au groupe entier
routeur_admin = APIRouter(prefix="/membres", tags=["membres"], dependencies=[Depends(verifier_admin)])


@routeur_admin.get("", response_model=list[MembreReponse])
def lister_membres(page=Depends(pagination)):
    skip, limit = page
    return MEMBRES[skip: skip + limit]


@routeur_admin.get("/{idMembre}", response_model=MembreReponse)
def lister_membres_par_id(membre=Depends(obtenir_membre_ou_404)):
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
