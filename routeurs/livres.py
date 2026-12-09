from fastapi import APIRouter, Depends, HTTPException

from data import LIVRES, EMPRUNTS, LIMITE_PAGINATION_MAX
from dependances import verifier_cle_admin, obtenir_livre_existant
from modeles import LivreCreate, LivreUpdate, LivreResponse

# Routes publiques : pas besoin de clé admin pour consulter les livres
router = APIRouter(prefix="/livres", tags=["livres"])

# Routes réservées à l'admin : création/modification/suppression d'un livre
# la dépendance est posée sur tout le routeur, pas route par route, donc
# impossible d'oublier la vérification sur une nouvelle route ajoutée ici
router_admin = APIRouter(prefix="/livres", tags=["livres"], dependencies=[Depends(verifier_cle_admin)])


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


@router_admin.post("")
def ajouter_livre(livre: LivreCreate):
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


@router_admin.put("/{idLivre}")
def modifier_livre(livre: LivreUpdate, livre_trouve: dict = Depends(obtenir_livre_existant)):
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


@router_admin.delete("/{idLivre}")
def supprimer_livre(livre_trouve: dict = Depends(obtenir_livre_existant)):
    for emprunt in EMPRUNTS:
        if emprunt["idLivre"] == livre_trouve["id"] and emprunt["date_retour"] is None:
            raise HTTPException(status_code=409, detail="Ce livre est actuellement emprunté")
    LIVRES.remove(livre_trouve)
    return {"message": f"Livre {livre_trouve['id']} supprimé"}
