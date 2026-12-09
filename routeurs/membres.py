from fastapi import APIRouter, Depends, HTTPException

from data import MEMBRES, LIMITE_PAGINATION_MAX
from dependances import verifier_cle_admin
from modeles import MembreCreate, MembreResponse

# Inscription publique, pas de clé admin nécessaire pour devenir membre
router = APIRouter(prefix="/membres", tags=["membres"])

# Consulter la liste des membres ou le détail d'un membre, ça c'est réservé
# à l'admin, donc dépendance posée sur tout ce routeur
router_admin = APIRouter(prefix="/membres", tags=["membres"], dependencies=[Depends(verifier_cle_admin)])


@router_admin.get("", response_model=list[MembreResponse])
def lister_membres(skip: int = 0, limit: int = 10):
    if skip < 0:
        raise HTTPException(status_code=400, detail="skip doit être >= 0")
    if limit < 1 or limit > LIMITE_PAGINATION_MAX:
        raise HTTPException(status_code=400, detail=f"limit doit être entre 1 et {LIMITE_PAGINATION_MAX}")
    return MEMBRES[skip: skip + limit]


@router_admin.get("/{idMembre}", response_model=MembreResponse)
def lister_membres_par_id(idMembre: str):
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
