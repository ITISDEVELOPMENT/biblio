from fastapi import APIRouter, Depends, HTTPException
from app.data import LIVRES
from app.modeles import LivreCreation, LivreModification, LivreReponse, LivreDetail
from app.dependances import verifier_admin, pagination, obtenir_livre_ou_404, compter_en_cours

routeur = APIRouter(prefix="/livres", tags=["livres"])


@routeur.get("", response_model=list[LivreDetail])
def lister_livres(page=Depends(pagination)):
    resultat = []
    for livre in LIVRES:
        disponibles = livre["exemplaires"] - compter_en_cours(livre["id"])
        resultat.append({**livre, "disponibles": disponibles})
    return resultat[page["skip"]: page["skip"] + page["limit"]]


@routeur.get("/recherche", response_model=list[LivreReponse])
def rechercher_livres(titre: str | None = None, auteur: str | None = None, categorie: str | None = None):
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


@routeur.get("/{idLivre}", response_model=LivreDetail)
def lister_livres_par_id(livre=Depends(obtenir_livre_ou_404)):
    return {**livre, "disponibles": livre["exemplaires"] - compter_en_cours(livre["id"])}


@routeur.post("", response_model=LivreReponse, dependencies=[Depends(verifier_admin)])
def ajouter_livre(fiche: LivreCreation):
    livre = {"id": f"L{len(LIVRES) + 1:03d}", **fiche.model_dump(mode="json")}
    LIVRES.append(livre)
    return livre


@routeur.put("/{idLivre}", response_model=LivreReponse, dependencies=[Depends(verifier_admin)])
def modifier_livre(modifs: LivreModification, livre=Depends(obtenir_livre_ou_404)):
    livre.update(modifs.model_dump(mode="json", exclude_none=True))
    return livre


@routeur.delete("/{idLivre}", dependencies=[Depends(verifier_admin)])
def supprimer_livre(livre=Depends(obtenir_livre_ou_404)):
    if compter_en_cours(livre["id"]) > 0:
        raise HTTPException(status_code=409, detail="Ce livre est actuellement emprunté")
    LIVRES.remove(livre)
    return {"message": f"Livre {livre['id']} supprimé"}