from fastapi import APIRouter, Depends

from app.dependances import (
    livre_avec_disponibles, obtenir_livre_ou_404, pagination,
    verifier_admin, verifier_livre_supprimable,
)
from app.donnees import LIVRES, nb_emprunts_en_cours_livre
from app.modeles import LivreCreation, LivreDispoReponse, LivreModification, LivreReponse

# Routes publiques
routeur = APIRouter(prefix="/livres", tags=["livres"])

# Routes admin : la garde s'applique au groupe entier, pas route par route
routeur_admin = APIRouter(prefix="/livres", tags=["livres"], dependencies=[Depends(verifier_admin)])


@routeur.get("", response_model=list[LivreDispoReponse])
def lister_livres(page=Depends(pagination)):
    skip, limit = page
    resultat = []
    for livre in LIVRES:
        en_cours = nb_emprunts_en_cours_livre(livre["id"])
        resultat.append({**livre, "disponibles": livre["exemplaires"] - en_cours})
    return resultat[skip: skip + limit]


@routeur.get("/recherche", response_model=list[LivreReponse])
def rechercher_livres(titre=None, auteur=None, categorie=None):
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


@routeur.get("/{idLivre}", response_model=LivreDispoReponse)
def lister_livres_par_id(livre=Depends(livre_avec_disponibles)):
    return livre


@routeur_admin.post("", response_model=LivreReponse)
def ajouter_livre(fiche: LivreCreation):
    livre = {"id": f"L{len(LIVRES) + 1:03d}", **fiche.model_dump(mode="json")}
    LIVRES.append(livre)
    return livre


@routeur_admin.put("/{idLivre}", response_model=LivreReponse)
def modifier_livre(fiche: LivreModification, livre=Depends(obtenir_livre_ou_404)):
    for champ, valeur in fiche.model_dump(exclude_none=True, mode="json").items():
        livre[champ] = valeur
    return livre


@routeur_admin.delete("/{idLivre}")
def supprimer_livre(livre=Depends(verifier_livre_supprimable)):
    LIVRES.remove(livre)
    return {"message": f"Livre {livre['id']} supprimé"}
