from fastapi import APIRouter, HTTPException, Query
from app.config import CLE_ADMIN, LIMITE_PAR_DEFAUT, LIMITE_MAX
from app.data import LIVRES, EMPRUNTS
from app.modeles import Categorie, LivreCreation, LivreModification, LivreReponse, LivreDetailReponse, MessageReponse

routeur = APIRouter(prefix="/livres", tags=["livres"])


@routeur.get("", response_model=list[LivreDetailReponse])
def lister_livres(skip: int = Query(0, ge=0), limit: int = Query(LIMITE_PAR_DEFAUT, ge=1, le=LIMITE_MAX)):
    resultat = []
    for livre in LIVRES:
        en_cours = 0
        for emprunt in EMPRUNTS:
            if emprunt["idLivre"] == livre["id"] and emprunt["date_retour"] is None:
                en_cours = en_cours + 1
        resultat.append({**livre, "disponibles": livre["exemplaires"] - en_cours})
    return resultat[skip: skip + limit]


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
def lister_livres_par_id(idLivre):
    for livre in LIVRES:
        if livre["id"] == idLivre:
            en_cours = 0
            for emprunt in EMPRUNTS:
                if emprunt["idLivre"] == idLivre and emprunt["date_retour"] is None:
                    en_cours = en_cours + 1
            return {**livre, "disponibles": livre["exemplaires"] - en_cours}
    raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")


@routeur.post("", response_model=LivreReponse)
def ajouter_livre(fiche: LivreCreation, cle: str):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    livre = fiche.model_dump()
    livre["id"] = f"L{len(LIVRES) + 1:03d}"
    LIVRES.append(livre)
    return livre


@routeur.put("/{idLivre}", response_model=LivreReponse)
def modifier_livre(idLivre: str, modif: LivreModification, cle: str):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    livre_trouve = None
    for livre in LIVRES:
        if livre["id"] == idLivre:
            livre_trouve = livre
    if livre_trouve is None:
        raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")
    if modif.titre is not None:
        livre_trouve["titre"] = modif.titre
    if modif.auteur is not None:
        livre_trouve["auteur"] = modif.auteur
    if modif.annee is not None:
        livre_trouve["annee"] = modif.annee
    if modif.categorie is not None:
        livre_trouve["categorie"] = modif.categorie
    if modif.exemplaires is not None:
        livre_trouve["exemplaires"] = modif.exemplaires
    return livre_trouve


@routeur.delete("/{idLivre}", response_model=MessageReponse)
def supprimer_livre(idLivre, cle):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    livre_trouve = None
    for livre in LIVRES:
        if livre["id"] == idLivre:
            livre_trouve = livre
    if livre_trouve is None:
        raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")
    for emprunt in EMPRUNTS:
        if emprunt["idLivre"] == idLivre and emprunt["date_retour"] is None:
            raise HTTPException(status_code=409, detail="Ce livre est actuellement emprunté")
    LIVRES.remove(livre_trouve)
    return {"message": f"Livre {idLivre} supprimé"}
