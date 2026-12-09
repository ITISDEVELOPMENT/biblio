from datetime import date, timedelta
from enum import Enum
from typing import Annotated

from fastapi import FastAPI, HTTPException
from pydantic import AfterValidator, BaseModel, EmailStr, Field

app = FastAPI()

CLE_ADMIN = "secret-biblio"

# ---------------------------------------------------------------------
# DONNÉES (en mémoire)
# ---------------------------------------------------------------------
aujourdhui = date.today()

LIVRES = [
    {"id": "L001", "titre": "Clean Code", "auteur": "Robert C. Martin", "isbn": "9780132350884", "annee": 2008, "categorie": "informatique", "exemplaires": 3},
    {"id": "L002", "titre": "Le Petit Prince", "auteur": "Antoine de Saint-Exupéry", "isbn": "9782070612758", "annee": 1943, "categorie": "roman", "exemplaires": 2},
    {"id": "L003", "titre": "Fluent Python", "auteur": "Luciano Ramalho", "isbn": "9781492056355", "annee": 2022, "categorie": "informatique", "exemplaires": 1},
    {"id": "L004", "titre": "Sapiens", "auteur": "Yuval Noah Harari", "isbn": "9782226257017", "annee": 2015, "categorie": "histoire", "exemplaires": 2},
    {"id": "L005", "titre": "L'Étranger", "auteur": "Albert Camus", "isbn": "9782070360024", "annee": 1942, "categorie": "roman", "exemplaires": 1},
    {"id": "L006", "titre": "Design Patterns", "auteur": "Gang of Four", "isbn": "9780201633610", "annee": 1994, "categorie": "informatique", "exemplaires": 2},
    {"id": "L007", "titre": "Une brève histoire du temps", "auteur": "Stephen Hawking", "isbn": "9782081211407", "annee": 1988, "categorie": "sciences", "exemplaires": 1},
    {"id": "L008", "titre": "1984", "auteur": "George Orwell", "isbn": "9782070368228", "annee": 1949, "categorie": "roman", "exemplaires": 2},
]

MEMBRES = [
    {"id": "M001", "nom": "Durand", "prenom": "Alice", "email": "alice@univ.fr", "type": "etudiant", "penalite": 0.0},
    {"id": "M002", "nom": "Martin", "prenom": "Bob", "email": "bob@univ.fr", "type": "etudiant", "penalite": 2.5},
    {"id": "M003", "nom": "Nguyen", "prenom": "Chloé", "email": "chloe@univ.fr", "type": "enseignant", "penalite": 0.0},
    {"id": "M004", "nom": "Diallo", "prenom": "David", "email": "david@univ.fr", "type": "etudiant", "penalite": 0.0},
]

EMPRUNTS = [
    {"id": "E001", "idLivre": "L001", "idMembre": "M001", "date_emprunt": str(aujourdhui - timedelta(days=3)), "date_retour_prevue": str(aujourdhui + timedelta(days=11)), "date_retour": None},
    {"id": "E002", "idLivre": "L003", "idMembre": "M001", "date_emprunt": str(aujourdhui - timedelta(days=20)), "date_retour_prevue": str(aujourdhui - timedelta(days=6)), "date_retour": None},
    {"id": "E003", "idLivre": "L005", "idMembre": "M003", "date_emprunt": str(aujourdhui - timedelta(days=30)), "date_retour_prevue": str(aujourdhui - timedelta(days=16)), "date_retour": None},
    {"id": "E004", "idLivre": "L001", "idMembre": "M004", "date_emprunt": str(aujourdhui - timedelta(days=40)), "date_retour_prevue": str(aujourdhui - timedelta(days=26)), "date_retour": str(aujourdhui - timedelta(days=25))},
    {"id": "E005", "idLivre": "L008", "idMembre": "M002", "date_emprunt": str(aujourdhui - timedelta(days=2)), "date_retour_prevue": str(aujourdhui + timedelta(days=12)), "date_retour": None},
]


# ---------------------------------------------------------------------
# MODÈLES (Pydantic) : forme des données en entrée et en sortie
# ---------------------------------------------------------------------
class Categorie(str, Enum):
    roman = "roman"
    informatique = "informatique"
    histoire = "histoire"
    sciences = "sciences"


class TypeMembre(str, Enum):
    etudiant = "etudiant"
    enseignant = "enseignant"


def _annee_pas_dans_le_futur(annee: int) -> int:
    if annee > date.today().year:
        raise ValueError("Année invalide : elle ne peut pas être dans le futur")
    return annee


Annee = Annotated[int, AfterValidator(_annee_pas_dans_le_futur)]
Isbn = Annotated[str, Field(min_length=13, max_length=13)]
Exemplaires = Annotated[int, Field(ge=1)]


class LivreCreation(BaseModel):
    titre: str
    auteur: str
    isbn: Isbn
    annee: Annee
    categorie: Categorie
    exemplaires: Exemplaires


class LivreModification(BaseModel):
    titre: str | None = None
    auteur: str | None = None
    annee: Annee | None = None
    categorie: Categorie | None = None
    exemplaires: Exemplaires | None = None


class Livre(BaseModel):
    id: str
    titre: str
    auteur: str
    isbn: Isbn
    annee: Annee
    categorie: Categorie
    exemplaires: Exemplaires


class LivreAvecDisponibilite(Livre):
    disponibles: int


class MembreCreation(BaseModel):
    nom: str
    prenom: str
    email: EmailStr
    type: TypeMembre


class Membre(BaseModel):
    id: str
    nom: str
    prenom: str
    email: EmailStr
    type: TypeMembre
    penalite: float


class Emprunt(BaseModel):
    id: str
    idLivre: str
    idMembre: str
    date_emprunt: date
    date_retour_prevue: date
    date_retour: date | None = None


class RetourEmprunt(BaseModel):
    emprunt: Emprunt
    jours_de_retard: int
    penalite: float


class Message(BaseModel):
    message: str


class EtatApi(Message):
    service: str


class TopLivre(BaseModel):
    titre: str
    nb_emprunts: int


class Statistiques(BaseModel):
    nb_livres: int
    nb_membres: int
    emprunts_en_cours: int
    emprunts_en_retard: int
    total_penalites: float
    top5: list[TopLivre]


# Pour tester que l'API est vivante
@app.get("/", tags=["apiTest"], response_model=EtatApi)
def root():
    return {"message": "API Fonctionne bien!", "service": "api-biblio"}


### LIVRES
@app.get("/livres", tags=["livres"], response_model=list[LivreAvecDisponibilite])
def lister_livres(skip: int = 0, limit: int = 10):
    if skip < 0:
        raise HTTPException(status_code=400, detail="skip doit être >= 0")
    if limit < 1 or limit > 50:
        raise HTTPException(status_code=400, detail="limit doit être entre 1 et 50")
    resultat = []
    for livre in LIVRES:
        en_cours = 0
        for emprunt in EMPRUNTS:
            if emprunt["idLivre"] == livre["id"] and emprunt["date_retour"] is None:
                en_cours = en_cours + 1
        resultat.append({**livre, "disponibles": livre["exemplaires"] - en_cours})
    return resultat[skip: skip + limit]


@app.get("/livres/recherche", tags=["livres"], response_model=list[Livre])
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


@app.get("/livres/{idLivre}", tags=["livres"], response_model=LivreAvecDisponibilite)
def lister_livres_par_id(idLivre: str):
    for livre in LIVRES:
        if livre["id"] == idLivre:
            en_cours = 0
            for emprunt in EMPRUNTS:
                if emprunt["idLivre"] == idLivre and emprunt["date_retour"] is None:
                    en_cours = en_cours + 1
            return {**livre, "disponibles": livre["exemplaires"] - en_cours}
    raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")


@app.post("/livres", tags=["livres"], response_model=Livre)
def ajouter_livre(cle: str, donnees: LivreCreation):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    livre = {"id": f"L{len(LIVRES) + 1:03d}", **donnees.model_dump(mode="json")}
    LIVRES.append(livre)
    return livre


@app.put("/livres/{idLivre}", tags=["livres"], response_model=Livre)
def modifier_livre(idLivre: str, cle: str, donnees: LivreModification):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    livre_trouve = None
    for livre in LIVRES:
        if livre["id"] == idLivre:
            livre_trouve = livre
    if livre_trouve is None:
        raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")
    # exclude_none : un champ absent (ou null) ne modifie rien, comme avant.
    livre_trouve.update(donnees.model_dump(mode="json", exclude_none=True))
    return livre_trouve


@app.delete("/livres/{idLivre}", tags=["livres"], response_model=Message)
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


### MEMBRES
@app.get("/membres", tags=["membres"], response_model=list[Membre])
def lister_membres(cle: str, skip: int = 0, limit: int = 10):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    if skip < 0:
        raise HTTPException(status_code=400, detail="skip doit être >= 0")
    if limit < 1 or limit > 50:
        raise HTTPException(status_code=400, detail="limit doit être entre 1 et 50")
    return MEMBRES[skip: skip + limit]


@app.get("/membres/{idMembre}", tags=["membres"], response_model=Membre)
def lister_membres_par_id(idMembre: str, cle: str):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    for membre in MEMBRES:
        if membre["id"] == idMembre:
            return membre
    raise HTTPException(status_code=404, detail=f"Membre {idMembre} introuvable")


@app.post("/membres", tags=["membres"], response_model=Membre)
def inscrire_membre(donnees: MembreCreation):
    for membre in MEMBRES:
        if membre["email"] == donnees.email:
            raise HTTPException(status_code=409, detail="Email déjà utilisé")
    membre = {
        "id": f"M{len(MEMBRES) + 1:03d}",
        **donnees.model_dump(mode="json"),
        "penalite": 0.0,
    }
    MEMBRES.append(membre)
    return membre


### EMPRUNTS
@app.get("/emprunts/moi", tags=["emprunts"], response_model=list[Emprunt])
def mes_emprunts(idMembre: str):
    membre_trouve = None
    for membre in MEMBRES:
        if membre["id"] == idMembre:
            membre_trouve = membre
    if membre_trouve is None:
        raise HTTPException(status_code=401, detail="Membre inconnu")
    resultat = []
    for emprunt in EMPRUNTS:
        if emprunt["idMembre"] == idMembre:
            resultat.append(emprunt)
    return resultat


@app.post("/emprunts", tags=["emprunts"], response_model=Emprunt)
def emprunter_livre(idMembre: str, idLivre: str):
    membre_trouve = None
    for membre in MEMBRES:
        if membre["id"] == idMembre:
            membre_trouve = membre
    if membre_trouve is None:
        raise HTTPException(status_code=401, detail="Membre inconnu")
    livre_trouve = None
    for livre in LIVRES:
        if livre["id"] == idLivre:
            livre_trouve = livre
    if livre_trouve is None:
        raise HTTPException(status_code=404, detail=f"Livre {idLivre} introuvable")
    if membre_trouve["penalite"] > 0:
        raise HTTPException(status_code=403, detail="Pénalité impayée : emprunt refusé")
    nb_emprunts_membre = 0
    for emprunt in EMPRUNTS:
        if emprunt["idMembre"] == idMembre and emprunt["date_retour"] is None:
            nb_emprunts_membre = nb_emprunts_membre + 1
    if membre_trouve["type"] == "etudiant":
        max_emprunts = 3
    else:
        max_emprunts = 5
    if nb_emprunts_membre >= max_emprunts:
        raise HTTPException(status_code=403, detail=f"Limite de {max_emprunts} emprunts atteinte")
    en_cours = 0
    for emprunt in EMPRUNTS:
        if emprunt["idLivre"] == idLivre and emprunt["date_retour"] is None:
            en_cours = en_cours + 1
    if livre_trouve["exemplaires"] - en_cours <= 0:
        raise HTTPException(status_code=409, detail="Plus d'exemplaire disponible")
    emprunt = {
        "id": f"E{len(EMPRUNTS) + 1:03d}",
        "idLivre": idLivre,
        "idMembre": idMembre,
        "date_emprunt": str(date.today()),
        "date_retour_prevue": str(date.today() + timedelta(days=14)),
        "date_retour": None,
    }
    EMPRUNTS.append(emprunt)
    return emprunt


@app.post("/emprunts/{idEmprunt}/retour", tags=["emprunts"], response_model=RetourEmprunt)
def retourner_livre(idEmprunt: str, idMembre: str):
    membre_trouve = None
    for membre in MEMBRES:
        if membre["id"] == idMembre:
            membre_trouve = membre
    if membre_trouve is None:
        raise HTTPException(status_code=401, detail="Membre inconnu")
    emprunt_trouve = None
    for emprunt in EMPRUNTS:
        if emprunt["id"] == idEmprunt:
            emprunt_trouve = emprunt
    if emprunt_trouve is None:
        raise HTTPException(status_code=404, detail=f"Emprunt {idEmprunt} introuvable")
    if emprunt_trouve["idMembre"] != idMembre:
        raise HTTPException(status_code=403, detail="Cet emprunt n'est pas le vôtre")
    if emprunt_trouve["date_retour"] is not None:
        raise HTTPException(status_code=409, detail="Livre déjà retourné")
    emprunt_trouve["date_retour"] = str(date.today())
    retard = (date.today() - date.fromisoformat(emprunt_trouve["date_retour_prevue"])).days
    penalite = 0.0
    if retard > 0:
        penalite = retard * 0.5
        membre_trouve["penalite"] = membre_trouve["penalite"] + penalite
    else:
        retard = 0
    return {"emprunt": emprunt_trouve, "jours_de_retard": retard, "penalite": penalite}


### STATISTIQUES
@app.get("/stats", tags=["stats"], response_model=Statistiques)
def statistiques(cle: str):
    if cle != CLE_ADMIN:
        raise HTTPException(status_code=401, detail="Clé admin invalide")
    compteur = {}
    for emprunt in EMPRUNTS:
        if emprunt["idLivre"] in compteur:
            compteur[emprunt["idLivre"]] = compteur[emprunt["idLivre"]] + 1
        else:
            compteur[emprunt["idLivre"]] = 1
    top = sorted(compteur.items(), key=lambda x: x[1], reverse=True)[:5]
    top5 = []
    for idLivre, nb in top:
        for livre in LIVRES:
            if livre["id"] == idLivre:
                top5.append({"titre": livre["titre"], "nb_emprunts": nb})
    en_cours = 0
    en_retard = 0
    for emprunt in EMPRUNTS:
        if emprunt["date_retour"] is None:
            en_cours = en_cours + 1
            if date.fromisoformat(emprunt["date_retour_prevue"]) < date.today():
                en_retard = en_retard + 1
    total_penalites = 0
    for membre in MEMBRES:
        total_penalites = total_penalites + membre["penalite"]
    return {
        "nb_livres": len(LIVRES),
        "nb_membres": len(MEMBRES),
        "emprunts_en_cours": en_cours,
        "emprunts_en_retard": en_retard,
        "total_penalites": total_penalites,
        "top5": top5,
    }
