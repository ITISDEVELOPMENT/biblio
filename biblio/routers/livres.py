from fastapi import APIRouter, HTTPException

from biblio.config import CLE_ADMIN, PAGINATION_LIMIT_MAX, Categorie
from biblio.data import LIVRES
from biblio.models import Livre, LivreAvecDisponibilite, LivreCreation, LivreModification, Message
from biblio.services.livres import avec_disponibilite, nb_exemplaires_empruntes, trouver_livre

router = APIRouter(prefix="/livres", tags=["livres"])


@router.get("", response_model=list[LivreAvecDisponibilite])
def lister_livres(skip: int = 0, limit: int = 10):
    if skip < 0:
        raise HTTPException(status_code=400, detail="skip doit être >= 0")
    if limit < 1 or limit > PAGINATION_LIMIT_MAX:
        raise HTTPException(status_code=400, detail=f"limit doit être entre 1 et {PAGINATION_LIMIT_MAX}")
    return [avec_disponibilite(livre) for livre in LIVRES][skip: skip + limit]


# /recherche doit être déclarée AVANT /{idLivre}, sinon "recherche"
# serait pris pour un identifiant de livre.
@router.get("/recherche", response_model=list[Livre])
def rechercher_livres(titre: str | None = None, auteur: str | None = None, categorie: Categorie | None = None):
    resultat = []
    for livre in LIVRES:
        if titre and titre.lower() not in livre["titre"].lower():
            continue
        if auteur and auteur.lower() not in livre["auteur"].lower():
            continue
        if categorie and livre["categorie"] != categorie:
            continue
        resultat.append(livre)
    return resultat


@router.get("/{idLivre}", response_model=LivreAvecDisponibilite)
def lister_livres_par_id(idLivre: str):
    livre = trouver_livre(idLivre)
    if livre is None:
        raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")
    return avec_disponibilite(livre)


@router.post("", response_model=Livre)
def ajouter_livre(cle: str, donnees: LivreCreation):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    livre = {"id": f"L{len(LIVRES) + 1:03d}", **donnees.model_dump(mode="json")}
    LIVRES.append(livre)
    return livre


@router.put("/{idLivre}", response_model=Livre)
def modifier_livre(idLivre: str, cle: str, donnees: LivreModification):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    livre = trouver_livre(idLivre)
    if livre is None:
        raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")
    livre.update(donnees.model_dump(mode="json", exclude_none=True))
    return livre


@router.delete("/{idLivre}", response_model=Message)
def supprimer_livre(idLivre: str, cle: str):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    livre = trouver_livre(idLivre)
    if livre is None:
        raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")
    if nb_exemplaires_empruntes(idLivre) > 0:
        raise HTTPException(status_code=409, detail="Ce livre est actuellement emprunté")
    LIVRES.remove(livre)
    return {"message": f"Livre {idLivre} supprimé"}
