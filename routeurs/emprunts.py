from datetime import date, timedelta

from fastapi import APIRouter, HTTPException

from data import LIVRES, MEMBRES, EMPRUNTS, DUREE_EMPRUNT_JOURS, PENALITE_PAR_JOUR_DE_RETARD, MAX_EMPRUNTS_PAR_TYPE
from modeles import EmpruntCreate, EmpruntResponse, RetourResponse

router = APIRouter(prefix="/emprunts", tags=["emprunts"])


@router.get("/moi", response_model=list[EmpruntResponse])
def mes_emprunts(idMembre: str):
    membre_trouve = None
    for membre in MEMBRES:
        if membre["id"] == idMembre:
            membre_trouve = membre
    if membre_trouve is None:
        raise HTTPException(status_code=401, detail="Membre inconnu")
    resultat = []
    for emprunt in EMPRUNTS:
        if emprunt["idMembre"] == idMembre:
            resultat.append(emprunt)
    return resultat


@router.post("", response_model=EmpruntResponse)
def emprunter_livre(emprunt_demande: EmpruntCreate):
    idMembre = emprunt_demande.idMembre
    idLivre = emprunt_demande.idLivre
    membre_trouve = None
    for membre in MEMBRES:
        if membre["id"] == idMembre:
            membre_trouve = membre
    if membre_trouve is None:
        raise HTTPException(status_code=401, detail="Membre inconnu")
    livre_trouve = None
    for livre in LIVRES:
        if livre["id"] == idLivre:
            livre_trouve = livre
    if livre_trouve is None:
        raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")
    if membre_trouve["penalite"] > 0:
        raise HTTPException(status_code=403, detail="Pénalité impayée : emprunt refusé")
    nb_emprunts_membre = 0
    for emprunt in EMPRUNTS:
        if emprunt["idMembre"] == idMembre and emprunt["date_retour"] is None:
            nb_emprunts_membre = nb_emprunts_membre + 1
    max_emprunts = MAX_EMPRUNTS_PAR_TYPE[membre_trouve["type"]]
    if nb_emprunts_membre >= max_emprunts:
        raise HTTPException(status_code=403, detail=f"Limite de {max_emprunts} emprunts atteinte")
    en_cours = 0
    for emprunt in EMPRUNTS:
        if emprunt["idLivre"] == idLivre and emprunt["date_retour"] is None:
            en_cours = en_cours + 1
    if livre_trouve["exemplaires"] - en_cours <= 0:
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


@router.post("/{idEmprunt}/retour", response_model=RetourResponse)
def retourner_livre(idEmprunt: str, idMembre: str):
    membre_trouve = None
    for membre in MEMBRES:
        if membre["id"] == idMembre:
            membre_trouve = membre
    if membre_trouve is None:
        raise HTTPException(status_code=401, detail="Membre inconnu")
    emprunt_trouve = None
    for emprunt in EMPRUNTS:
        if emprunt["id"] == idEmprunt:
            emprunt_trouve = emprunt
    if emprunt_trouve is None:
        raise HTTPException(status_code=404, detail=f"Emprunt {idEmprunt} introuvable")
    if emprunt_trouve["idMembre"] != idMembre:
        raise HTTPException(status_code=403, detail="Cet emprunt n'est pas le vôtre")
    if emprunt_trouve["date_retour"] is not None:
        raise HTTPException(status_code=409, detail="Livre déjà retourné")
    emprunt_trouve["date_retour"] = str(date.today())
    retard = (date.today() - date.fromisoformat(emprunt_trouve["date_retour_prevue"])).days
    penalite = 0.0
    if retard > 0:
        penalite = retard * PENALITE_PAR_JOUR_DE_RETARD
        membre_trouve["penalite"] = membre_trouve["penalite"] + penalite
    else:
        retard = 0
    return {"emprunt": emprunt_trouve, "jours_de_retard": retard, "penalite": penalite}
