from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

CLE = {"cle": "secret-biblio"}


def livre_valide(**changements) -> dict:
    livre = {
        "titre": "Dune",
        "auteur": "Frank Herbert",
        "isbn": "9782266320481",
        "annee": 1965,
        "categorie": "roman",
        "exemplaires": 2,
    }
    livre.update(changements)
    return livre
