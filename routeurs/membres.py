from fastapi import APIRouter, HTTPException

from data import MEMBRES, CLE_ADMIN, LIMITE_PAGINATION_MAX
from modeles import MembreCreate, MembreResponse

router = APIRouter(prefix="/membres", tags=["membres"])


@router.get("", response_model=list[MembreResponse])
def lister_membres(cle: str, skip: int = 0, limit: int = 10):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    if skip < 0:
        raise HTTPException(status_code=400, detail="skip doit être >= 0")
    if limit < 1 or limit > LIMITE_PAGINATION_MAX:
        raise HTTPException(status_code=400, detail=f"limit doit être entre 1 et {LIMITE_PAGINATION_MAX}")
    return MEMBRES[skip: skip + limit]


@router.get("/{idMembre}", response_model=MembreResponse)
def lister_membres_par_id(idMembre: str, cle: str):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    for membre in MEMBRES:
        if membre["id"] == idMembre:
            return membre
    raise HTTPException(status_code=404, detail=f"Membre {idMembre} introuvable")


@router.post("", response_model=MembreResponse)
def inscrire_membre(membre: MembreCreate):
    for m in MEMBRES:
        if m["email"] == membre.email:
            raise HTTPException(status_code=409, detail="Email déjà utilisé")
    nouveau_membre = {
        "id": f"M{len(MEMBRES) + 1:03d}",
        "nom": membre.nom,
        "prenom": membre.prenom,
        "email": membre.email,
        "type": membre.type.value,
        "penalite": 0.0,
    }
    MEMBRES.append(nouveau_membre)
    return nouveau_membre
