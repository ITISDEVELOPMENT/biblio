from datetime import date
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, EmailStr, field_validator

# Un modèle par usage (création / modification / réponse) et pas un seul
# modèle réutilisé partout, parce que la forme des données n'est pas la
# même selon le moment : à la création il n'y a pas encore de "id" ni de
# "disponibles" (calculé), et à la modification tous les champs doivent
# pouvoir être absents (on ne modifie que ce qu'on envoie).
# Voir ANALYSE.md étape 1 pour la justification complète.


class CategorieLivre(str, Enum):
    roman = "roman"
    informatique = "informatique"
    histoire = "histoire"
    sciences = "sciences"


class TypeMembre(str, Enum):
    etudiant = "etudiant"
    enseignant = "enseignant"


class LivreCreate(BaseModel):
    titre: str = Field(min_length=1)
    auteur: str = Field(min_length=1)
    isbn: str = Field(min_length=13, max_length=13)
    annee: int
    categorie: CategorieLivre
    exemplaires: int = Field(ge=1)

    @field_validator("annee")
    @classmethod
    def annee_pas_dans_le_futur(cls, valeur):
        if valeur > date.today().year:
            raise ValueError("Année invalide")
        return valeur


class LivreUpdate(BaseModel):
    titre: Optional[str] = Field(default=None, min_length=1)
    auteur: Optional[str] = Field(default=None, min_length=1)
    annee: Optional[int] = None
    categorie: Optional[CategorieLivre] = None
    exemplaires: Optional[int] = Field(default=None, ge=1)

    @field_validator("annee")
    @classmethod
    def annee_pas_dans_le_futur(cls, valeur):
        if valeur is not None and valeur > date.today().year:
            raise ValueError("Année invalide")
        return valeur


class LivreResponse(BaseModel):
    id: str
    titre: str
    auteur: str
    isbn: str
    annee: int
    categorie: CategorieLivre
    exemplaires: int
    disponibles: int


class MembreCreate(BaseModel):
    nom: str = Field(min_length=1)
    prenom: str = Field(min_length=1)
    email: EmailStr
    type: TypeMembre


class MembreResponse(BaseModel):
    id: str
    nom: str
    prenom: str
    email: EmailStr
    type: TypeMembre
    penalite: float


class EmpruntCreate(BaseModel):
    idMembre: str
    idLivre: str


class EmpruntResponse(BaseModel):
    id: str
    idLivre: str
    idMembre: str
    date_emprunt: str
    date_retour_prevue: str
    date_retour: Optional[str] = None


class RetourResponse(BaseModel):
    emprunt: EmpruntResponse
    jours_de_retard: int
    penalite: float
