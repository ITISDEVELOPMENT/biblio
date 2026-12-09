from fastapi import APIRouter, HTTPException

from biblio.config import CLE_ADMIN, PAGINATION_LIMIT_MAX
from biblio.data import MEMBRES
from biblio.models import Membre, MembreCreation
from biblio.services.membres import email_deja_utilise, trouver_membre

router = APIRouter(prefix="/membres", tags=["membres"])


@router.get("", response_model=list[Membre])
def lister_membres(cle: str, skip: int = 0, limit: int = 10):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    if skip < 0:
        raise HTTPException(status_code=400, detail="skip doit être >= 0")
    if limit < 1 or limit > PAGINATION_LIMIT_MAX:
        raise HTTPException(status_code=400, detail=f"limit doit être entre 1 et {PAGINATION_LIMIT_MAX}")
    return MEMBRES[skip: skip + limit]


@router.get("/{idMembre}", response_model=Membre)
def lister_membres_par_id(idMembre: str, cle: str):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    membre = trouver_membre(idMembre)
    if membre is None:
        raise HTTPException(status_code=404, detail=f"Membre {idMembre} introuvable")
    return membre


@router.post("", response_model=Membre)
def inscrire_membre(donnees: MembreCreation):
    if email_deja_utilise(donnees.email):
        raise HTTPException(status_code=409, detail="Email déjà utilisé")
    membre = {
        "id": f"M{len(MEMBRES) + 1:03d}",
        **donnees.model_dump(mode="json"),
        "penalite": 0.0,
    }
    MEMBRES.append(membre)
    return membre
