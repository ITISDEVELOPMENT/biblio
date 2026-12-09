from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException
from app.data import EMPRUNTS
from app.config import DUREE_EMPRUNT_JOURS, PENALITE_PAR_JOUR
from app.dependances import (obtenir_membre_connecte, obtenir_livre_ou_404, verifier_droit_emprunter, compter_en_cours)

routeur = APIRouter(prefix="/emprunts", tags=["emprunts"])


@routeur.get("/moi")
def mes_emprunts(membre=Depends(obtenir_membre_connecte)):
    resultat = []
    for emprunt in EMPRUNTS:
        if emprunt["idMembre"] == membre["id"]:
            resultat.append(emprunt)
    return resultat


@routeur.post("")
def emprunter_livre(membre=Depends(verifier_droit_emprunter), livre=Depends(obtenir_livre_ou_404)):
    if livre["exemplaires"] - compter_en_cours(livre["id"]) <= 0:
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


@routeur.post("/{idEmprunt}/retour")
def retourner_livre(idEmprunt: str, membre=Depends(obtenir_membre_connecte)):
    emprunt_trouve = None
    for emprunt in EMPRUNTS:
        if emprunt["id"] == idEmprunt:
            emprunt_trouve = emprunt
    if emprunt_trouve is None:
        raise HTTPException(status_code=404, detail=f"Emprunt {idEmprunt} introuvable")
    if emprunt_trouve["idMembre"] != membre["id"]:
        raise HTTPException(status_code=403, detail="Cet emprunt n'est pas le vôtre")
    if emprunt_trouve["date_retour"] is not None:
        raise HTTPException(status_code=409, detail="Livre déjà retourné")
    emprunt_trouve["date_retour"] = str(date.today())
    retard = (date.today() - date.fromisoformat(emprunt_trouve["date_retour_prevue"])).days
    penalite = 0.0
    if retard > 0:
        penalite = retard * PENALITE_PAR_JOUR
        membre["penalite"] = membre["penalite"] + penalite
    else:
        retard = 0
    return {"emprunt": emprunt_trouve, "jours_de_retard": retard, "penalite": penalite}