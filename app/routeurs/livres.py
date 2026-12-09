from fastapi import APIRouter, HTTPException, Query

from app.constantes import CLE_ADMIN
from app.donnees import EMPRUNTS, LIVRES, nb_emprunts_en_cours_livre, trouver_livre
from app.modeles import LivreCreation, LivreDispoReponse, LivreModification, LivreReponse

routeur = APIRouter(prefix="/livres", tags=["livres"])


@routeur.get("", response_model=list[LivreDispoReponse])
def lister_livres(skip: int = Query(default=0, ge=0), limit: int = Query(default=10, ge=1, le=50)):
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
def lister_livres_par_id(idLivre):
    livre = trouver_livre(idLivre)
    if livre is None:
        raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")
    en_cours = nb_emprunts_en_cours_livre(idLivre)
    return {**livre, "disponibles": livre["exemplaires"] - en_cours}


@routeur.post("", response_model=LivreReponse)
def ajouter_livre(fiche: LivreCreation, cle: str):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    livre = {"id": f"L{len(LIVRES) + 1:03d}", **fiche.model_dump(mode="json")}
    LIVRES.append(livre)
    return livre


@routeur.put("/{idLivre}", response_model=LivreReponse)
def modifier_livre(idLivre, fiche: LivreModification, cle: str):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    livre_trouve = trouver_livre(idLivre)
    if livre_trouve is None:
        raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")
    for champ, valeur in fiche.model_dump(exclude_none=True, mode="json").items():
        livre_trouve[champ] = valeur
    return livre_trouve


@routeur.delete("/{idLivre}")
def supprimer_livre(idLivre, cle):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    livre_trouve = trouver_livre(idLivre)
    if livre_trouve is None:
        raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")
    for emprunt in EMPRUNTS:
        if emprunt["idLivre"] == idLivre and emprunt["date_retour"] is None:
            raise HTTPException(status_code=409, detail="Ce livre est actuellement emprunté")
    LIVRES.remove(livre_trouve)
    return {"message": f"Livre {idLivre} supprimé"}
