from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException

from data import EMPRUNTS, DUREE_EMPRUNT_JOURS, PENALITE_PAR_JOUR_DE_RETARD, MAX_EMPRUNTS_PAR_TYPE
from dependances import membre_identifie, obtenir_membre_de_la_demande, obtenir_livre_de_la_demande, recuperer_emprunt_du_membre
from modeles import EmpruntCreate, EmpruntResponse, RetourResponse

router = APIRouter(prefix="/emprunts", tags=["emprunts"])


@router.get("/moi", response_model=list[EmpruntResponse])
def mes_emprunts(membre: dict = Depends(membre_identifie)):
    resultat = []
    for emprunt in EMPRUNTS:
        if emprunt["idMembre"] == membre["id"]:
            resultat.append(emprunt)
    return resultat


@router.post("", response_model=EmpruntResponse)
def emprunter_livre(
    emprunt: EmpruntCreate,
    membre: dict = Depends(obtenir_membre_de_la_demande),
    livre: dict = Depends(obtenir_livre_de_la_demande),
):
    if membre["penalite"] > 0:
        raise HTTPException(status_code=403, detail="Pénalité impayée : emprunt refusé")
    nb_emprunts_membre = 0
    for e in EMPRUNTS:
        if e["idMembre"] == membre["id"] and e["date_retour"] is None:
            nb_emprunts_membre = nb_emprunts_membre + 1
    max_emprunts = MAX_EMPRUNTS_PAR_TYPE[membre["type"]]
    if nb_emprunts_membre >= max_emprunts:
        raise HTTPException(status_code=403, detail=f"Limite de {max_emprunts} emprunts atteinte")
    en_cours = 0
    for e in EMPRUNTS:
        if e["idLivre"] == livre["id"] and e["date_retour"] is None:
            en_cours = en_cours + 1
    if livre["exemplaires"] - en_cours <= 0:
        raise HTTPException(status_code=409, detail="Plus d'exemplaire disponible")
    nouvel_emprunt = {
        "id": f"E{len(EMPRUNTS) + 1:03d}",
        "idLivre": livre["id"],
        "idMembre": membre["id"],
        "date_emprunt": str(date.today()),
        "date_retour_prevue": str(date.today() + timedelta(days=DUREE_EMPRUNT_JOURS)),
        "date_retour": None,
    }
    EMPRUNTS.append(nouvel_emprunt)
    return nouvel_emprunt


@router.post("/{idEmprunt}/retour", response_model=RetourResponse)
def retourner_livre(
    membre: dict = Depends(membre_identifie),
    emprunt_trouve: dict = Depends(recuperer_emprunt_du_membre),
):
    if emprunt_trouve["date_retour"] is not None:
        raise HTTPException(status_code=409, detail="Livre déjà retourné")
    emprunt_trouve["date_retour"] = str(date.today())
    retard = (date.today() - date.fromisoformat(emprunt_trouve["date_retour_prevue"])).days
    penalite = 0.0
    if retard > 0:
        penalite = retard * PENALITE_PAR_JOUR_DE_RETARD
        membre["penalite"] = membre["penalite"] + penalite
    else:
        retard = 0
    return {"emprunt": emprunt_trouve, "jours_de_retard": retard, "penalite": penalite}
