"""Fonctions métier sur les membres (aucune notion HTTP ici)."""
from biblio.data import MEMBRES


def trouver_membre(id_membre: str) -> dict | None:
    for membre in MEMBRES:
        if membre["id"] == id_membre:
            return membre
    return None


def email_deja_utilise(email: str) -> bool:
    return any(m["email"] == email for m in MEMBRES)
