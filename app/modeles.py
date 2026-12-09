from pydantic import BaseModel, Field
from enum import Enum
from datetime import date
from app.config import LONGUEUR_ISBN

class Categorie(str, Enum):
    roman = "roman"
    informatique = "informatique"
    histoire = "histoire"
    sciences = "sciences"


class TypeMembre(str, Enum):
    etudiant = "etudiant"
    enseignant = "enseignant"

### LIVRES

# Création d'un livre
class LivreCreation(BaseModel):
    titre: str = Field(examples=["Clean Code"])
    auteur: str = Field(examples=["Robert C. Martin"])
    isbn: str = Field(min_length=LONGUEUR_ISBN, max_length=LONGUEUR_ISBN, examples=["9780132350884"])
    annee: int = Field(le=date.today().year, examples=[2008])
    categorie: Categorie
    exemplaires: int = Field(ge=1, examples=[3])


# Modification d'un livre
class LivreModification(BaseModel):
    titre: str | None = None
    auteur: str | None = None
    annee: int | None = Field(default=None, le=date.today().year)
    categorie: Categorie | None = None
    exemplaires: int | None = Field(default=None, ge=1)

# Ce qu'on renvoie
class LivreReponse(BaseModel):
    id: str
    titre: str
    auteur: str
    isbn: str
    annee: int
    categorie: Categorie
    exemplaires: int

# Ce qu'on renvoie avec les exemplaires dispo
class LivreDetailReponse(BaseModel):
    id: str
    titre: str
    auteur: str
    isbn: str
    annee: int
    categorie: Categorie
    exemplaires: int
    disponibles: int

# Pour le message de suppression d'un livre
class MessageReponse(BaseModel):
    message: str

### MEMBRES

# Inscription d'un membre
class MembreCreation(BaseModel):
    nom: str = Field(examples=["Durand"])
    prenom: str = Field(examples=["Alice"])
    email: str = Field(pattern=r"^.+@.+\..+$", examples=["alice@univ.fr"])
    type: TypeMembre


# Ce qu'on renvoie
class MembreReponse(BaseModel):
    id: str
    nom: str
    prenom: str
    email: str
    type: TypeMembre
    penalite: float


### EMPRUNTS

# Ce qu'on renvoie
class EmpruntReponse(BaseModel):
    id: str
    idLivre: str
    idMembre: str
    date_emprunt: str
    date_retour_prevue: str
    date_retour: str | None


# Ce qu'on renvoie quand on rend un livre
class RetourReponse(BaseModel):
    emprunt: EmpruntReponse
    jours_de_retard: int
    penalite: float


### STATS

class TopLivre(BaseModel):
    titre: str
    nb_emprunts: int


class StatsReponse(BaseModel):
    nb_livres: int
    nb_membres: int
    emprunts_en_cours: int
    emprunts_en_retard: int
    total_penalites: float
    top5: list[TopLivre]
