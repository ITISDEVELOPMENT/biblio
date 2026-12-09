from fastapi import APIRouter, HTTPException
from datetime import date, timedelta

from app.constantes import DUREE_EMPRUNT_JOURS, MAX_EMPRUNTS_SIMULTANES, PENALITE_PAR_JOUR
from app.donnees import (
    EMPRUNTS, MEMBRES, nb_emprunts_en_cours_livre, nb_emprunts_en_cours_membre,
    trouver_emprunt, trouver_livre, trouver_membre,
)
from app.modeles import EmpruntCreation, EmpruntReponse, RetourReponse

routeur = APIRouter(prefix="/emprunts", tags=["emprunts"])


@routeur.get("/moi", response_model=list[EmpruntReponse])
def mes_emprunts(idMembre):
    membre_trouve = trouver_membre(idMembre)
    if membre_trouve is None:
        raise HTTPException(status_code=401, detail="Membre inconnu")
    resultat = []
    for emprunt in EMPRUNTS:
        if emprunt["idMembre"] == idMembre:
            resultat.append(emprunt)
    return resultat


@routeur.post("", response_model=EmpruntReponse)
def emprunter_livre(fiche: EmpruntCreation):
    idMembre = fiche.idMembre
    idLivre = fiche.idLivre
    membre_trouve = trouver_membre(idMembre)
    if membre_trouve is None:
        raise HTTPException(status_code=401, detail="Membre inconnu")
    livre_trouve = trouver_livre(idLivre)
    if livre_trouve is None:
        raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")
    if membre_trouve["penalite"] > 0:
        raise HTTPException(status_code=403, detail="Pénalité impayée : emprunt refusé")
    nb_emprunts_membre = nb_emprunts_en_cours_membre(idMembre)
    max_emprunts = MAX_EMPRUNTS_SIMULTANES[membre_trouve["type"]]
    if nb_emprunts_membre >= max_emprunts:
        raise HTTPException(status_code=403, detail=f"Limite de {max_emprunts} emprunts atteinte")
    en_cours = nb_emprunts_en_cours_livre(idLivre)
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


@routeur.post("/{idEmprunt}/retour", response_model=RetourReponse)
def retourner_livre(idEmprunt, idMembre):
    membre_trouve = trouver_membre(idMembre)
    if membre_trouve is None:
        raise HTTPException(status_code=401, detail="Membre inconnu")
    emprunt_trouve = trouver_emprunt(idEmprunt)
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
        penalite = retard * PENALITE_PAR_JOUR
        membre_trouve["penalite"] = membre_trouve["penalite"] + penalite
    else:
        retard = 0
    return {"emprunt": emprunt_trouve, "jours_de_retard": retard, "penalite": penalite}
