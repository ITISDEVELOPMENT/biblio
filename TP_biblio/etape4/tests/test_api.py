"""Scénarios de test de l'étape 4.  Lancement : python -m pytest -v"""
import copy

import pytest
from fastapi.testclient import TestClient

from biblio import data
from main import app

client = TestClient(app)
ADMIN = {"cle": "secret-biblio"}
LIVRE_OK = {
    "titre": "Dune", "auteur": "Frank Herbert", "isbn": "9782266320481",
    "annee": 1965, "categorie": "roman", "exemplaires": 2,
}


@pytest.fixture(autouse=True)
def donnees_neuves():
    """Chaque test repart des données d'origine (les listes sont restaurées sur place)."""
    sauvegarde = {nom: copy.deepcopy(getattr(data, nom)) for nom in ("LIVRES", "MEMBRES", "EMPRUNTS")}
    yield
    for nom, contenu in sauvegarde.items():
        getattr(data, nom)[:] = contenu


# --- Cas qui fonctionnent --------------------------------------------------
def test_api_vivante():
    r = client.get("/")
    assert r.status_code == 200
    assert r.json() == {"message": "API Fonctionne bien!", "service": "api-biblio"}


def test_lister_livres_avec_disponibilite_et_pagination():
    r = client.get("/livres", params={"skip": 0, "limit": 2})
    assert r.status_code == 200
    livres = r.json()
    assert [l["id"] for l in livres] == ["L001", "L002"]
    assert livres[0]["disponibles"] == 2  # 3 exemplaires, 1 emprunt en cours (E001)


def test_ajouter_livre():
    r = client.post("/livres", params=ADMIN, json=LIVRE_OK)
    assert r.status_code == 200
    assert r.json() == {"id": "L009", **LIVRE_OK}


def test_modifier_livre_partiellement():
    r = client.put("/livres/L002", params=ADMIN, json={"exemplaires": 5})
    assert r.status_code == 200
    assert r.json()["exemplaires"] == 5
    assert r.json()["titre"] == "Le Petit Prince"  # inchangé


def test_retour_en_retard_cree_une_penalite():
    r = client.post("/emprunts/E002/retour", params={"idMembre": "M001"})
    assert r.status_code == 200
    assert r.json()["jours_de_retard"] == 6
    assert r.json()["penalite"] == 3.0  # 6 jours x 0,50 €


def test_stats():
    r = client.get("/stats", params=ADMIN)
    assert r.status_code == 200
    assert r.json()["top5"][0] == {"titre": "Clean Code", "nb_emprunts": 2}


# --- Cas d'erreur ------------------------------------------------------------
def test_cle_admin_invalide():
    r = client.post("/livres", params={"cle": "mauvaise"}, json=LIVRE_OK)
    assert r.status_code == 401
    assert r.json()["detail"] == "Clé admin invalide"


def test_cle_admin_verifiee_avant_les_donnees():
    # Même avec des données invalides, la clé est contrôlée en premier (comme avant).
    r = client.post("/livres", params={"cle": "mauvaise"}, json={"exemplaires": "trois"})
    assert r.status_code == 401


def test_cle_admin_manquante():
    assert client.get("/membres").status_code == 422
    assert client.get("/stats").status_code == 422


def test_livre_introuvable():
    r = client.get("/livres/L999")
    assert r.status_code == 404
    assert r.json()["detail"] == "Livre L999 introuvable"


@pytest.mark.parametrize("champ, valeur", [
    ("exemplaires", "trois"),
    ("exemplaires", 0),
    ("isbn", "123"),
    ("categorie", "bd"),
    ("annee", 3000),
])
def test_livre_invalide(champ, valeur):
    r = client.post("/livres", params=ADMIN, json={**LIVRE_OK, champ: valeur})
    assert r.status_code == 422


def test_pagination_invalide():
    assert client.get("/livres", params={"limit": 100}).status_code == 422
    assert client.get("/livres", params={"skip": -1}).status_code == 422


def test_inscription_email_deja_utilise():
    r = client.post("/membres", json={"nom": "A", "prenom": "B", "email": "alice@univ.fr", "type": "etudiant"})
    assert r.status_code == 409


def test_inscription_type_invalide():
    r = client.post("/membres", json={"nom": "A", "prenom": "B", "email": "z@univ.fr", "type": "prof"})
    assert r.status_code == 422


def test_membre_inconnu():
    r = client.get("/emprunts/moi", params={"idMembre": "M999"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Membre inconnu"


def test_emprunt_refuse_si_penalite():
    r = client.post("/emprunts", params={"idMembre": "M002", "idLivre": "L002"})
    assert r.status_code == 403


def test_livre_inexistant_verifie_avant_penalite():
    # M002 a une pénalité, mais le livre n'existe pas : 404 d'abord (comme avant).
    r = client.post("/emprunts", params={"idMembre": "M002", "idLivre": "L999"})
    assert r.status_code == 404


def test_limite_emprunts_etudiant():
    # M001 (étudiant) a déjà 2 emprunts en cours, la limite est 3.
    assert client.post("/emprunts", params={"idMembre": "M001", "idLivre": "L002"}).status_code == 200
    r = client.post("/emprunts", params={"idMembre": "M001", "idLivre": "L004"})
    assert r.status_code == 403
    assert r.json()["detail"] == "Limite de 3 emprunts atteinte"


def test_plus_d_exemplaire():
    r = client.post("/emprunts", params={"idMembre": "M004", "idLivre": "L005"})
    assert r.status_code == 409


def test_retour_emprunt_d_un_autre():
    r = client.post("/emprunts/E001/retour", params={"idMembre": "M003"})
    assert r.status_code == 403


def test_supprimer_livre_emprunte():
    r = client.delete("/livres/L001", params=ADMIN)
    assert r.status_code == 409
