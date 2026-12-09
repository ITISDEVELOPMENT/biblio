"""Fonctions métier sur les emprunts (aucune notion HTTP ici)."""
from datetime import date

from biblio.config import PENALITE_PAR_JOUR_DE_RETARD
from biblio.data import EMPRUNTS


def trouver_emprunt(id_emprunt: str) -> dict | None:
    for emprunt in EMPRUNTS:
        if emprunt["id"] == id_emprunt:
            return emprunt
    return None


def nb_emprunts_en_cours_du_membre(id_membre: str) -> int:
    return sum(
        1 for e in EMPRUNTS
        if e["idMembre"] == id_membre and e["date_retour"] is None
    )


def calculer_retard_et_penalite(date_retour_prevue: str) -> tuple[int, float]:
    """Renvoie (jours de retard, pénalité en euros). 0 si rendu à temps."""
    retard = (date.today() - date.fromisoformat(date_retour_prevue)).days
    if retard <= 0:
        return 0, 0.0
    return retard, retard * PENALITE_PAR_JOUR_DE_RETARD
