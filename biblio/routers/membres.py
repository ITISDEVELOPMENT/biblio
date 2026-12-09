from fastapi import APIRouter, Depends, HTTPException

from biblio.data import MEMBRES
from biblio.dependencies import Pagination, pagination, verifier_cle_admin
from biblio.models import Membre, MembreCreation
from biblio.services.membres import email_deja_utilise, trouver_membre

# Inscription : route publique
router = APIRouter(prefix="/membres", tags=["membres"])

# Consultation des membres : réservée à l'admin, pour tout le groupe
router_admin = APIRouter(
    prefix="/membres",
    tags=["membres"],
    dependencies=[Depends(verifier_cle_admin)],
)


@router_admin.get("", response_model=list[Membre])
def lister_membres(page: Pagination = Depends(pagination)):
    return page.appliquer(MEMBRES)


@router_admin.get("/{idMembre}", response_model=Membre)
def lister_membres_par_id(idMembre: str):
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
