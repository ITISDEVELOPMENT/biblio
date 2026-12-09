from fastapi import APIRouter, HTTPException

from data import LIVRES, EMPRUNTS, CLE_ADMIN, LIMITE_PAGINATION_MAX
from modeles import LivreCreate, LivreUpdate, LivreResponse

router = APIRouter(prefix="/livres", tags=["livres"])


@router.get("", response_model=list[LivreResponse])
def lister_livres(skip: int = 0, limit: int = 10):
    if skip < 0:
        raise HTTPException(status_code=400, detail="skip doit être >= 0")
    if limit < 1 or limit > LIMITE_PAGINATION_MAX:
        raise HTTPException(status_code=400, detail=f"limit doit être entre 1 et {LIMITE_PAGINATION_MAX}")
    resultat = []
    for livre in LIVRES:
        en_cours = 0
        for emprunt in EMPRUNTS:
            if emprunt["idLivre"] == livre["id"] and emprunt["date_retour"] is None:
                en_cours = en_cours + 1
        resultat.append({**livre, "disponibles": livre["exemplaires"] - en_cours})
    return resultat[skip: skip + limit]


@router.get("/recherche")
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


@router.get("/{idLivre}", response_model=LivreResponse)
def lister_livres_par_id(idLivre: str):
    for livre in LIVRES:
        if livre["id"] == idLivre:
            en_cours = 0
            for emprunt in EMPRUNTS:
                if emprunt["idLivre"] == idLivre and emprunt["date_retour"] is None:
                    en_cours = en_cours + 1
            return {**livre, "disponibles": livre["exemplaires"] - en_cours}
    raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")


@router.post("")
def ajouter_livre(livre: LivreCreate, cle: str):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    nouveau_livre = {
        "id": f"L{len(LIVRES) + 1:03d}",
        "titre": livre.titre,
        "auteur": livre.auteur,
        "isbn": livre.isbn,
        "annee": livre.annee,
        "categorie": livre.categorie.value,
        "exemplaires": livre.exemplaires,
    }
    LIVRES.append(nouveau_livre)
    return nouveau_livre


@router.put("/{idLivre}")
def modifier_livre(idLivre: str, livre: LivreUpdate, cle: str):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    livre_trouve = None
    for item in LIVRES:
        if item["id"] == idLivre:
            livre_trouve = item
    if livre_trouve is None:
        raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")
    if livre.titre is not None:
        livre_trouve["titre"] = livre.titre
    if livre.auteur is not None:
        livre_trouve["auteur"] = livre.auteur
    if livre.annee is not None:
        livre_trouve["annee"] = livre.annee
    if livre.categorie is not None:
        livre_trouve["categorie"] = livre.categorie.value
    if livre.exemplaires is not None:
        livre_trouve["exemplaires"] = livre.exemplaires
    return livre_trouve


@router.delete("/{idLivre}")
def supprimer_livre(idLivre: str, cle: str):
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
