from pydantic import BaseModel, EmailStr

from biblio.config import TypeMembre


class MembreCreation(BaseModel):
    """Données envoyées pour INSCRIRE un membre."""
    nom: str
    prenom: str
    email: EmailStr  # remplace le test manuel '"@" in email and "." in email'
    type: TypeMembre


class Membre(BaseModel):
    """Membre RENVOYÉ par l'API : + id et pénalité (gérés par le serveur)."""
    id: str
    nom: str
    prenom: str
    email: EmailStr
    type: TypeMembre
    penalite: float
