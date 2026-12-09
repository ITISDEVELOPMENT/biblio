"""Fonctions métier sur les livres (aucune notion HTTP ici)."""
from biblio.data import EMPRUNTS, LIVRES


def trouver_livre(id_livre: str) -> dict | None:
    for livre in LIVRES:
        if livre["id"] == id_livre:
            return livre
    return None


def nb_exemplaires_empruntes(id_livre: str) -> int:
    """Nombre d'exemplaires de ce livre actuellement empruntés (non rendus)."""
    return sum(
        1 for e in EMPRUNTS
        if e["idLivre"] == id_livre and e["date_retour"] is None
    )


def avec_disponibilite(livre: dict) -> dict:
    return {**livre, "disponibles": livre["exemplaires"] - nb_exemplaires_empruntes(livre["id"])}
