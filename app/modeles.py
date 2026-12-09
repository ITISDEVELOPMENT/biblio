from datetime import date
from enum import Enum

from pydantic import BaseModel, EmailStr, Field

MOTIF_ISBN = r"^\d{13}$"
ANNEE_MAX = date.today().year


class Categorie(str, Enum):
    roman = "roman"
    informatique = "informatique"
    histoire = "histoire"
    sciences = "sciences"


class TypeMembre(str, Enum):
    etudiant = "etudiant"
    enseignant = "enseignant"


### FICHE POUR LIVRES
class LivreCreation(BaseModel):
    titre: str = Field(min_length=1)
    auteur: str = Field(min_length=1)
    isbn: str = Field(pattern=MOTIF_ISBN)
    annee: int = Field(le=ANNEE_MAX)
    categorie: Categorie
    exemplaires: int = Field(ge=1)


class LivreModification(BaseModel):
    titre: str | None = Field(default=None, min_length=1)
    auteur: str | None = Field(default=None, min_length=1)
    annee: int | None = Field(default=None, le=ANNEE_MAX)
    categorie: Categorie | None = None
    exemplaires: int | None = Field(default=None, ge=1)


class LivreReponse(BaseModel):
    id: str
    titre: str
    auteur: str
    isbn: str
    annee: int
    categorie: Categorie
    exemplaires: int


class LivreDispoReponse(LivreReponse):
    disponibles: int


### FICHE POUR MEMBRES
class MembreCreation(BaseModel):
    nom: str = Field(min_length=1)
    prenom: str = Field(min_length=1)
    email: EmailStr
    type: TypeMembre


class MembreReponse(BaseModel):
    id: str
    nom: str
    prenom: str
    email: EmailStr
    type: TypeMembre
    penalite: float


### FICHE POUR EMPRUNTS
class EmpruntCreation(BaseModel):
    idMembre: str
    idLivre: str


class EmpruntReponse(BaseModel):
    id: str
    idLivre: str
    idMembre: str
    date_emprunt: date
    date_retour_prevue: date
    date_retour: date | None


class RetourReponse(BaseModel):
    emprunt: EmpruntReponse
    jours_de_retard: int
    penalite: float


### FICHE POUR STATS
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
