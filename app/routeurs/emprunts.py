from fastapi import APIRouter, HTTPException, Depends
from datetime import date, timedelta
from app.config import DUREE_EMPRUNT_JOURS, MAX_EMPRUNTS_ETUDIANT, MAX_EMPRUNTS_ENSEIGNANT, PENALITE_PAR_JOUR, PENALITE_MAX_POUR_EMPRUNTER
from app.data import EMPRUNTS, compter_emprunts_en_cours
from app.modeles import EmpruntReponse, RetourReponse
from app.dependances import obtenir_membre_connecte, obtenir_livre_ou_404, obtenir_emprunt_du_membre

routeur = APIRouter(prefix="/emprunts", tags=["emprunts"])


@routeur.get("/moi", response_model=list[EmpruntReponse])
def mes_emprunts(membre: dict = Depends(obtenir_membre_connecte)):
    resultat = []
    for emprunt in EMPRUNTS:
        if emprunt["idMembre"] == membre["id"]:
            resultat.append(emprunt)
    return resultat


@routeur.post("", response_model=EmpruntReponse)
def emprunter_livre(membre: dict = Depends(obtenir_membre_connecte), livre: dict = Depends(obtenir_livre_ou_404)):
    if membre["penalite"] > PENALITE_MAX_POUR_EMPRUNTER:
        raise HTTPException(status_code=403, detail="Pénalité impayée : emprunt refusé")
    nb_emprunts_membre = 0
    for emprunt in EMPRUNTS:
        if emprunt["idMembre"] == membre["id"] and emprunt["date_retour"] is None:
            nb_emprunts_membre = nb_emprunts_membre + 1
    if membre["type"] == "etudiant":
        max_emprunts = MAX_EMPRUNTS_ETUDIANT
    else:
        max_emprunts = MAX_EMPRUNTS_ENSEIGNANT
    if nb_emprunts_membre >= max_emprunts:
        raise HTTPException(status_code=403, detail=f"Limite de {max_emprunts} emprunts atteinte")
    if livre["exemplaires"] - compter_emprunts_en_cours(livre["id"]) <= 0:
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


@routeur.post("/{idEmprunt}/retour", response_model=RetourReponse)
def retourner_livre(membre: dict = Depends(obtenir_membre_connecte), emprunt: dict = Depends(obtenir_emprunt_du_membre)):
    if emprunt["date_retour"] is not None:
        raise HTTPException(status_code=409, detail="Livre déjà retourné")
    emprunt["date_retour"] = str(date.today())
    retard = (date.today() - date.fromisoformat(emprunt["date_retour_prevue"])).days
    penalite = 0.0
    if retard > 0:
        penalite = retard * PENALITE_PAR_JOUR
        membre["penalite"] = membre["penalite"] + penalite
    else:
        retard = 0
    return {"emprunt": emprunt, "jours_de_retard": retard, "penalite": penalite}
