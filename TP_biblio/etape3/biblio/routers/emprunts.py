from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException

from biblio.config import DUREE_EMPRUNT_JOURS
from biblio.data import EMPRUNTS
from biblio.dependencies import (
    emprunt_du_membre,
    livre_existant,
    membre_autorise_a_emprunter,
    membre_connecte,
)
from biblio.models import Emprunt, RetourEmprunt
from biblio.services.emprunts import calculer_retard_et_penalite
from biblio.services.livres import nb_exemplaires_empruntes

# Toutes les routes d'emprunt exigent un membre connecté (protection de groupe).
# FastAPI met le résultat en cache pendant la requête : si une route redemande
# membre_connecte, la vérification n'est pas refaite.
router = APIRouter(
    prefix="/emprunts",
    tags=["emprunts"],
    dependencies=[Depends(membre_connecte)],
)


@router.get("/moi", response_model=list[Emprunt])
def mes_emprunts(membre: dict = Depends(membre_connecte)):
    return [e for e in EMPRUNTS if e["idMembre"] == membre["id"]]


@router.post("", response_model=Emprunt)
def emprunter_livre(
    # L'ordre compte : on vérifie le livre (404) avant les droits du membre (403),
    # comme dans l'API d'origine.
    livre: dict = Depends(livre_existant),
    membre: dict = Depends(membre_autorise_a_emprunter),
):
    if livre["exemplaires"] - nb_exemplaires_empruntes(livre["id"]) <= 0:
        raise HTTPException(status_code=409, detail="Plus d'exemplaire disponible")
    emprunt = {
        "id": f"E{len(EMPRUNTS) + 1:03d}",
        "idLivre": livre["id"],
        "idMembre": membre["id"],
        "date_emprunt": str(date.today()),
        "date_retour_prevue": str(date.today() + timedelta(days=DUREE_EMPRUNT_JOURS)),
        "date_retour": None,
    }
    EMPRUNTS.append(emprunt)
    return emprunt


@router.post("/{idEmprunt}/retour", response_model=RetourEmprunt)
def retourner_livre(
    emprunt: dict = Depends(emprunt_du_membre),
    membre: dict = Depends(membre_connecte),
):
    if emprunt["date_retour"] is not None:
        raise HTTPException(status_code=409, detail="Livre déjà retourné")
    emprunt["date_retour"] = str(date.today())
    retard, penalite = calculer_retard_et_penalite(emprunt["date_retour_prevue"])
    membre["penalite"] = membre["penalite"] + penalite
    return {"emprunt": emprunt, "jours_de_retard": retard, "penalite": penalite}
