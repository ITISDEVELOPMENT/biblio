from fastapi import APIRouter, Depends
from datetime import date, timedelta

from app.constantes import DUREE_EMPRUNT_JOURS, PENALITE_PAR_JOUR
from app.dependances import (
    obtenir_membre_connecte, verifier_emprunt_autorise, verifier_retour_autorise,
)
from app.donnees import EMPRUNTS
from app.modeles import EmpruntReponse, RetourReponse

routeur = APIRouter(prefix="/emprunts", tags=["emprunts"])


@routeur.get("/moi", response_model=list[EmpruntReponse])
def mes_emprunts(membre=Depends(obtenir_membre_connecte)):
    resultat = []
    for emprunt in EMPRUNTS:
        if emprunt["idMembre"] == membre["id"]:
            resultat.append(emprunt)
    return resultat


@routeur.post("", response_model=EmpruntReponse)
def emprunter_livre(accord=Depends(verifier_emprunt_autorise)):
    membre, livre = accord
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


@routeur.post("/{idEmprunt}/retour", response_model=RetourReponse)
def retourner_livre(accord=Depends(verifier_retour_autorise)):
    emprunt, membre = accord
    emprunt["date_retour"] = str(date.today())
    retard = (date.today() - date.fromisoformat(emprunt["date_retour_prevue"])).days
    penalite = 0.0
    if retard > 0:
        penalite = retard * PENALITE_PAR_JOUR
        membre["penalite"] = membre["penalite"] + penalite
    else:
        retard = 0
    return {"emprunt": emprunt, "jours_de_retard": retard, "penalite": penalite}
