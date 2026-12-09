"""Règles de la bibliothèque.

C'est le SEUL endroit à modifier si une règle change
(ex. : passer à 21 jours d'emprunt -> changer DUREE_EMPRUNT_JOURS).
"""
from enum import Enum

# --- Sécurité -------------------------------------------------------------
CLE_ADMIN = "secret-biblio"


# --- Listes fermées de valeurs -----------------------------------------------
class Categorie(str, Enum):
    roman = "roman"
    informatique = "informatique"
    histoire = "histoire"
    sciences = "sciences"


class TypeMembre(str, Enum):
    etudiant = "etudiant"
    enseignant = "enseignant"


# --- Règles d'emprunt -------------------------------------------------------
DUREE_EMPRUNT_JOURS = 14
PENALITE_PAR_JOUR_DE_RETARD = 0.5  # en euros
MAX_EMPRUNTS = {
    TypeMembre.etudiant: 3,
    TypeMembre.enseignant: 5,
}

# --- Livres -----------------------------------------------------------------
LONGUEUR_ISBN = 13
EXEMPLAIRES_MIN = 1

# --- Pagination -------------------------------------------------------------
PAGINATION_LIMIT_DEFAUT = 10
PAGINATION_LIMIT_MAX = 50

# --- Statistiques -----------------------------------------------------------
TAILLE_TOP_LIVRES = 5
