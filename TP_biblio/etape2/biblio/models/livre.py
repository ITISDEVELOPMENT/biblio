from datetime import date
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

from biblio.config import EXEMPLAIRES_MIN, LONGUEUR_ISBN, Categorie


def _annee_pas_dans_le_futur(annee: int) -> int:
    # Validation "dynamique" (dépend de la date du jour) : impossible avec un
    # simple Field(le=...), d'où un validateur.
    if annee > date.today().year:
        raise ValueError("Année invalide : elle ne peut pas être dans le futur")
    return annee


# Types réutilisables : chaque règle n'est écrite qu'une seule fois.
Annee = Annotated[int, AfterValidator(_annee_pas_dans_le_futur)]
Isbn = Annotated[str, Field(min_length=LONGUEUR_ISBN, max_length=LONGUEUR_ISBN)]
Exemplaires = Annotated[int, Field(ge=EXEMPLAIRES_MIN)]


class LivreCreation(BaseModel):
    """Données envoyées pour CRÉER un livre (tout est obligatoire)."""
    titre: str
    auteur: str
    isbn: Isbn
    annee: Annee
    categorie: Categorie
    exemplaires: Exemplaires


class LivreModification(BaseModel):
    """Données envoyées pour MODIFIER un livre : tout est optionnel,
    et l'ISBN n'est pas modifiable (comme dans l'API d'origine)."""
    titre: str | None = None
    auteur: str | None = None
    annee: Annee | None = None
    categorie: Categorie | None = None
    exemplaires: Exemplaires | None = None


class Livre(BaseModel):
    """Livre RENVOYÉ par l'API : l'id généré + tous les champs du livre."""
    id: str
    titre: str
    auteur: str
    isbn: Isbn
    annee: Annee
    categorie: Categorie
    exemplaires: Exemplaires


class LivreAvecDisponibilite(Livre):
    """Livre renvoyé par les routes de consultation : + nb d'exemplaires libres."""
    disponibles: int
