from fastapi import APIRouter, HTTPException, Depends
from app.data import LIVRES, compter_emprunts_en_cours
from app.modeles import Categorie, LivreCreation, LivreModification, LivreReponse, LivreDetailReponse, MessageReponse
from app.dependances import verifier_admin, pagination, obtenir_livre_ou_404

routeur = APIRouter(prefix="/livres", tags=["livres"])


@routeur.get("", response_model=list[LivreDetailReponse])
def lister_livres(page: dict = Depends(pagination)):
    resultat = []
    for livre in LIVRES:
        disponibles = livre["exemplaires"] - compter_emprunts_en_cours(livre["id"])
        resultat.append({**livre, "disponibles": disponibles})
    return resultat[page["skip"]: page["skip"] + page["limit"]]


# Doit rester avant /{idLivre}, sinon "recherche" est pris pour un id
@routeur.get("/recherche", response_model=list[LivreReponse])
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


@routeur.get("/{idLivre}", response_model=LivreDetailReponse)
def lister_livres_par_id(livre: dict = Depends(obtenir_livre_ou_404)):
    disponibles = livre["exemplaires"] - compter_emprunts_en_cours(livre["id"])
    return {**livre, "disponibles": disponibles}


@routeur.post("", response_model=LivreReponse, dependencies=[Depends(verifier_admin)])
def ajouter_livre(fiche: LivreCreation):
    livre = fiche.model_dump()
    livre["id"] = f"L{len(LIVRES) + 1:03d}"
    LIVRES.append(livre)
    return livre


@routeur.put("/{idLivre}", response_model=LivreReponse, dependencies=[Depends(verifier_admin)])
def modifier_livre(modif: LivreModification, livre: dict = Depends(obtenir_livre_ou_404)):
    if modif.titre is not None:
        livre["titre"] = modif.titre
    if modif.auteur is not None:
        livre["auteur"] = modif.auteur
    if modif.annee is not None:
        livre["annee"] = modif.annee
    if modif.categorie is not None:
        livre["categorie"] = modif.categorie
    if modif.exemplaires is not None:
        livre["exemplaires"] = modif.exemplaires
    return livre


@routeur.delete("/{idLivre}", response_model=MessageReponse, dependencies=[Depends(verifier_admin)])
def supprimer_livre(livre: dict = Depends(obtenir_livre_ou_404)):
    if compter_emprunts_en_cours(livre["id"]) > 0:
        raise HTTPException(status_code=409, detail="Ce livre est actuellement emprunté")
    LIVRES.remove(livre)
    return {"message": f"Livre {livre['id']} supprimé"}
