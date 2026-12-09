# Données en mémoire + helpers de recherche et de comptage partagés.
from datetime import date, timedelta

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


def trouver_livre(id_livre: str):
    for livre in LIVRES:
        if livre["id"] == id_livre:
            return livre
    return None


def trouver_membre(id_membre: str):
    for membre in MEMBRES:
        if membre["id"] == id_membre:
            return membre
    return None


def trouver_emprunt(id_emprunt: str):
    for emprunt in EMPRUNTS:
        if emprunt["id"] == id_emprunt:
            return emprunt
    return None


def nb_emprunts_en_cours_livre(id_livre: str) -> int:
    en_cours = 0
    for emprunt in EMPRUNTS:
        if emprunt["idLivre"] == id_livre and emprunt["date_retour"] is None:
            en_cours = en_cours + 1
    return en_cours


def nb_emprunts_en_cours_membre(id_membre: str) -> int:
    en_cours = 0
    for emprunt in EMPRUNTS:
        if emprunt["idMembre"] == id_membre and emprunt["date_retour"] is None:
            en_cours = en_cours + 1
    return en_cours
