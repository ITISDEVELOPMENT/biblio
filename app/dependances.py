# Dépendances FastAPI réutilisables (Depends).
# Chaque dépendance remplace une répétition relevée à l'étape 0.
from fastapi import Depends, HTTPException, Query

from app.constantes import CLE_ADMIN, MAX_EMPRUNTS_SIMULTANES, PAGINATION_MAX
from app.donnees import (
    nb_emprunts_en_cours_livre, nb_emprunts_en_cours_membre,
    trouver_emprunt, trouver_livre, trouver_membre,
)
from app.modeles import EmpruntCreation


def verifier_admin(cle: str):
    """Garde admin : remplace le bloc if cle != CLE_ADMIN répété 6 fois."""
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")


def pagination(skip: int = Query(default=0, ge=0), limit: int = Query(default=10, ge=1, le=PAGINATION_MAX)):
    """Validation de la pagination, identique dans /livres et /membres."""
    return skip, limit


def obtenir_livre_ou_404(idLivre: str):
    """Recherche d'un livre par id : remplace la boucle + 404 répétée."""
    livre = trouver_livre(idLivre)
    if livre is None:
        raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")
    return livre


def obtenir_membre_ou_404(idMembre: str):
    """Recherche d'un membre par id côté admin (404)."""
    membre = trouver_membre(idMembre)
    if membre is None:
        raise HTTPException(status_code=404, detail=f"Membre {idMembre} introuvable")
    return membre


def obtenir_membre_connecte(idMembre: str):
    """Vérifie que le membre existe : 401 'Membre inconnu' comme avant."""
    membre = trouver_membre(idMembre)
    if membre is None:
        raise HTTPException(status_code=401, detail="Membre inconnu")
    return membre


def obtenir_emprunt_ou_404(idEmprunt: str):
    emprunt = trouver_emprunt(idEmprunt)
    if emprunt is None:
        raise HTTPException(status_code=404, detail=f"Emprunt {idEmprunt} introuvable")
    return emprunt


def livre_avec_disponibles(livre=Depends(obtenir_livre_ou_404)):
    """Chaîne : utilise obtenir_livre_ou_404 puis ajoute le calcul 'disponibles'."""
    en_cours = nb_emprunts_en_cours_livre(livre["id"])
    return {**livre, "disponibles": livre["exemplaires"] - en_cours}


def verifier_livre_supprimable(livre=Depends(obtenir_livre_ou_404)):
    """Chaîne : livre trouvé + pas d'emprunt en cours (sinon 409)."""
    if nb_emprunts_en_cours_livre(livre["id"]) > 0:
        raise HTTPException(status_code=409, detail="Ce livre est actuellement emprunté")
    return livre


def verifier_retour_autorise(
    membre=Depends(obtenir_membre_connecte),
    emprunt=Depends(obtenir_emprunt_ou_404),
):
    """Chaîne double : membre connu + emprunt trouvé + à soi + pas déjà rendu."""
    if emprunt["idMembre"] != membre["id"]:
        raise HTTPException(status_code=403, detail="Cet emprunt n'est pas le vôtre")
    if emprunt["date_retour"] is not None:
        raise HTTPException(status_code=409, detail="Livre déjà retourné")
    return emprunt, membre


def verifier_emprunt_autorise(fiche: EmpruntCreation):
    """Toutes les règles métier d'un emprunt, dans l'ordre d'origine."""
    membre = trouver_membre(fiche.idMembre)
    if membre is None:
        raise HTTPException(status_code=401, detail="Membre inconnu")
    livre = trouver_livre(fiche.idLivre)
    if livre is None:
        raise HTTPException(status_code=404, detail=f"Livre {fiche.idLivre} introuvable")
    if membre["penalite"] > 0:
        raise HTTPException(status_code=403, detail="Pénalité impayée : emprunt refusé")
    max_emprunts = MAX_EMPRUNTS_SIMULTANES[membre["type"]]
    if nb_emprunts_en_cours_membre(fiche.idMembre) >= max_emprunts:
        raise HTTPException(status_code=403, detail=f"Limite de {max_emprunts} emprunts atteinte")
    if livre["exemplaires"] - nb_emprunts_en_cours_livre(fiche.idLivre) <= 0:
        raise HTTPException(status_code=409, detail="Plus d'exemplaire disponible")
    return membre, livre
