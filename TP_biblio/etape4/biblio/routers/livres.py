from fastapi import APIRouter, Depends, HTTPException

from biblio.config import Categorie
from biblio.data import LIVRES
from biblio.dependencies import Pagination, livre_existant, pagination, verifier_cle_admin
from biblio.models import Livre, LivreAvecDisponibilite, LivreCreation, LivreModification, Message
from biblio.services.livres import avec_disponibilite, nb_exemplaires_empruntes

# Routes publiques (consultation)
router = APIRouter(prefix="/livres", tags=["livres"])

# Routes d'administration : la clé admin est vérifiée pour TOUT le groupe
router_admin = APIRouter(
    prefix="/livres",
    tags=["livres"],
    dependencies=[Depends(verifier_cle_admin)],
)


@router.get("", response_model=list[LivreAvecDisponibilite])
def lister_livres(page: Pagination = Depends(pagination)):
    return page.appliquer([avec_disponibilite(livre) for livre in LIVRES])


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
def lister_livres_par_id(livre: dict = Depends(livre_existant)):
    return avec_disponibilite(livre)


@router_admin.post("", response_model=Livre)
def ajouter_livre(donnees: LivreCreation):
    livre = {"id": f"L{len(LIVRES) + 1:03d}", **donnees.model_dump(mode="json")}
    LIVRES.append(livre)
    return livre


@router_admin.put("/{idLivre}", response_model=Livre)
def modifier_livre(donnees: LivreModification, livre: dict = Depends(livre_existant)):
    # exclude_none : un champ absent (ou null) ne modifie rien, comme avant.
    livre.update(donnees.model_dump(mode="json", exclude_none=True))
    return livre


@router_admin.delete("/{idLivre}", response_model=Message)
def supprimer_livre(livre: dict = Depends(livre_existant)):
    if nb_exemplaires_empruntes(livre["id"]) > 0:
        raise HTTPException(status_code=409, detail="Ce livre est actuellement emprunté")
    LIVRES.remove(livre)
    return {"message": f"Livre {livre['id']} supprimé"}
