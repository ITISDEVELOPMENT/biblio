from datetime import date

from pydantic import BaseModel


class Emprunt(BaseModel):
    """Emprunt RENVOYÉ par l'API.

    Pas de modèle de création : pour emprunter, on envoie seulement
    idMembre et idLivre en paramètres (URL inchangée).
    """
    id: str
    idLivre: str
    idMembre: str
    date_emprunt: date
    date_retour_prevue: date
    date_retour: date | None = None


class RetourEmprunt(BaseModel):
    """Réponse de la route de retour d'un livre."""
    emprunt: Emprunt
    jours_de_retard: int
    penalite: float
