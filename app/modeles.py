from datetime import date
from enum import Enum
from pydantic import BaseModel, Field

ANNEE_COURANTE = date.today().year
MOTIF_EMAIL = r"^.+@.+\..+$"

class Categorie(str, Enum):
    roman = "roman"
    informatique = "informatique"
    histoire = "histoire"
    sciences = "sciences"


class TypeMembre(str, Enum):
    etudiant = "etudiant"
    enseignant = "enseignant"

# LIVRES
class LivreCreation(BaseModel):
    titre: str
    auteur: str
    isbn: str = Field(min_length=13, max_length=13)
    annee: int = Field(le=ANNEE_COURANTE)
    categorie: Categorie
    exemplaires: int = Field(ge=1)


class LivreModification(BaseModel):
    titre: str | None = None
    auteur: str | None = None
    annee: int | None = Field(default=None, le=ANNEE_COURANTE)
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


class LivreDetail(LivreReponse):
    disponibles: int


# MEMBRES
class MembreCreation(BaseModel):
    nom: str
    prenom: str
    email: str = Field(pattern=MOTIF_EMAIL)
    type: TypeMembre


class MembreReponse(BaseModel):
    id: str
    nom: str
    prenom: str
    email: str
    type: TypeMembre
    penalite: float