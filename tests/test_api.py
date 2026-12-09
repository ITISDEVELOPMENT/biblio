# Tests de non-régression du refactoring (lancer : .venv/Scripts/python -m pytest)
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

CLE = {"cle": "secret-biblio"}

LIVRE_OK = {
    "titre": "Test Livre",
    "auteur": "Moi",
    "isbn": "9780000000000",
    "annee": 2020,
    "categorie": "roman",
    "exemplaires": 2,
}


def test_racine():
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["service"] == "api-biblio"


def test_liste_livres_avec_disponibles():
    r = client.get("/livres", params={"limit": 1})
    assert r.status_code == 200
    livre = r.json()[0]
    assert livre["id"] == "L001"
    assert livre["disponibles"] == 2  # 3 exemplaires - 1 emprunt en cours


def test_livre_introuvable():
    r = client.get("/livres/NOPE")
    assert r.status_code == 404


def test_ajout_livre_sans_cle_refuse():
    r = client.post("/livres", json=LIVRE_OK)
    assert r.status_code == 422  # cle est un paramètre requis


def test_ajout_livre_mauvaise_cle():
    r = client.post("/livres", params=CLE | {"cle": "nope"}, json=LIVRE_OK)
    assert r.status_code == 401


def test_ajout_livre_categorie_inconnue():
    r = client.post("/livres", params=CLE, json=LIVRE_OK | {"categorie": "poesie"})
    assert r.status_code == 422


def test_ajout_livre_ok():
    r = client.post("/livres", params=CLE, json=LIVRE_OK)
    assert r.status_code == 200
    assert r.json()["titre"] == "Test Livre"


def test_emprunt_membre_inconnu():
    r = client.post("/emprunts", json={"idMembre": "M999", "idLivre": "L001"})
    assert r.status_code == 401


def test_emprunt_penalite_impayee():
    # M002 a penalite = 2.5 dans les données initiales
    r = client.post("/emprunts", json={"idMembre": "M002", "idLivre": "L002"})
    assert r.status_code == 403


def test_retour_deja_effectue():
    # E004 est déjà retourné dans les données initiales
    r = client.post("/emprunts/E004/retour", params={"idMembre": "M004"})
    assert r.status_code == 409


def test_retour_pas_le_votre():
    # E001 appartient à M001, pas à M003
    r = client.post("/emprunts/E001/retour", params={"idMembre": "M003"})
    assert r.status_code == 403


def test_stats_protegees():
    assert client.get("/stats").status_code == 422  # cle manquante
    assert client.get("/stats", params={"cle": "nope"}).status_code == 401
    r = client.get("/stats", params=CLE)
    assert r.status_code == 200
    assert "nb_livres" in r.json()
