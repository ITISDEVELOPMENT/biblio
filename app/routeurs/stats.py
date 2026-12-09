from fastapi import APIRouter, HTTPException
from datetime import date

from app.constantes import CLE_ADMIN, NB_TOP_LIVRES
from app.donnees import EMPRUNTS, LIVRES, MEMBRES
from app.modeles import StatsReponse

routeur = APIRouter(prefix="/stats", tags=["stats"])


@routeur.get("", response_model=StatsReponse)
def statistiques(cle):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    compteur = {}
    for emprunt in EMPRUNTS:
        if emprunt["idLivre"] in compteur:
            compteur[emprunt["idLivre"]] = compteur[emprunt["idLivre"]] + 1
        else:
            compteur[emprunt["idLivre"]] = 1
    top = sorted(compteur.items(), key=lambda x: x[1], reverse=True)[:NB_TOP_LIVRES]
    top5 = []
    for idLivre, nb in top:
        for livre in LIVRES:
            if livre["id"] == idLivre:
                top5.append({"titre": livre["titre"], "nb_emprunts": nb})
    en_cours = 0
    en_retard = 0
    for emprunt in EMPRUNTS:
        if emprunt["date_retour"] is None:
            en_cours = en_cours + 1
            if date.fromisoformat(emprunt["date_retour_prevue"]) < date.today():
                en_retard = en_retard + 1
    total_penalites = 0
    for membre in MEMBRES:
        total_penalites = total_penalites + membre["penalite"]
    return {
        "nb_livres": len(LIVRES),
        "nb_membres": len(MEMBRES),
        "emprunts_en_cours": en_cours,
        "emprunts_en_retard": en_retard,
        "total_penalites": total_penalites,
        "top5": top5,
    }
