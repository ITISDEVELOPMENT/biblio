from datetime import date, timedelta

from fastapi import APIRouter, HTTPException

from biblio.config import DUREE_EMPRUNT_JOURS, MAX_EMPRUNTS, TypeMembre
from biblio.data import EMPRUNTS
from biblio.models import Emprunt, RetourEmprunt
from biblio.services.emprunts import (
    calculer_retard_et_penalite,
    nb_emprunts_en_cours_du_membre,
    trouver_emprunt,
)
from biblio.services.livres import nb_exemplaires_empruntes, trouver_livre
from biblio.services.membres import trouver_membre

router = APIRouter(prefix="/emprunts", tags=["emprunts"])


@router.get("/moi", response_model=list[Emprunt])
def mes_emprunts(idMembre: str):
    membre = trouver_membre(idMembre)
    if membre is None:
        raise HTTPException(status_code=401, detail="Membre inconnu")
    return [e for e in EMPRUNTS if e["idMembre"] == idMembre]


@router.post("", response_model=Emprunt)
def emprunter_livre(idMembre: str, idLivre: str):
    membre = trouver_membre(idMembre)
    if membre is None:
        raise HTTPException(status_code=401, detail="Membre inconnu")
    livre = trouver_livre(idLivre)
    if livre is None:
        raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")
    if membre["penalite"] > 0:
        raise HTTPException(status_code=403, detail="Pénalité impayée : emprunt refusé")
    max_emprunts = MAX_EMPRUNTS[TypeMembre(membre["type"])]
    if nb_emprunts_en_cours_du_membre(idMembre) >= max_emprunts:
        raise HTTPException(status_code=403, detail=f"Limite de {max_emprunts} emprunts atteinte")
    if livre["exemplaires"] - nb_exemplaires_empruntes(idLivre) <= 0:
        raise HTTPException(status_code=409, detail="Plus d'exemplaire disponible")
    emprunt = {
        "id": f"E{len(EMPRUNTS) + 1:03d}",
        "idLivre": idLivre,
        "idMembre": idMembre,
        "date_emprunt": str(date.today()),
        "date_retour_prevue": str(date.today() + timedelta(days=DUREE_EMPRUNT_JOURS)),
        "date_retour": None,
    }
    EMPRUNTS.append(emprunt)
    return emprunt


@router.post("/{idEmprunt}/retour", response_model=RetourEmprunt)
def retourner_livre(idEmprunt: str, idMembre: str):
    membre = trouver_membre(idMembre)
    if membre is None:
        raise HTTPException(status_code=401, detail="Membre inconnu")
    emprunt = trouver_emprunt(idEmprunt)
    if emprunt is None:
        raise HTTPException(status_code=404, detail=f"Emprunt {idEmprunt} introuvable")
    if emprunt["idMembre"] != idMembre:
        raise HTTPException(status_code=403, detail="Cet emprunt n'est pas le vôtre")
    if emprunt["date_retour"] is not None:
        raise HTTPException(status_code=409, detail="Livre déjà retourné")
    emprunt["date_retour"] = str(date.today())
    retard, penalite = calculer_retard_et_penalite(emprunt["date_retour_prevue"])
    membre["penalite"] = membre["penalite"] + penalite
    return {"emprunt": emprunt, "jours_de_retard": retard, "penalite": penalite}
