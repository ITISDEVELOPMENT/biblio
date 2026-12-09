from datetime import date, timedelta

from app.config import DUREE_EMPRUNT_JOURS
from app.tests.outils import client, CLE, livre_valide


# 1. Lire un livre : il doit avoir le nombre d'exemplaires dispo
def test_lire_un_livre():
    reponse = client.get("/livres/L001")

    assert reponse.status_code == 200
    assert reponse.json()["titre"] == "Clean Code"
    assert reponse.json()["disponibles"] == 2


# 2. Emprunter un livre : la date de retour est dans DUREE_EMPRUNT_JOURS jours
def test_emprunter_un_livre():
    reponse = client.post("/emprunts", params={"idMembre": "M004", "idLivre": "L004"})

    assert reponse.status_code == 200
    assert reponse.json()["date_retour_prevue"] == str(date.today() + timedelta(days=DUREE_EMPRUNT_JOURS))


# 3. Catégorie qui n'existe pas : refusée par le modèle
def test_ajouter_livre_categorie_inconnue():
    reponse = client.post("/livres", params=CLE, json=livre_valide(categorie="bd"))

    assert reponse.status_code == 422


# 4. limit trop grand : refusé par la dépendance pagination
def test_limit_trop_grand():
    reponse = client.get("/livres", params={"limit": 51})

    assert reponse.status_code == 422


# 5. Supprimer un livre qui est emprunté
def test_supprimer_livre_emprunte():
    reponse = client.delete("/livres/L001", params=CLE)

    assert reponse.status_code == 409
    assert reponse.json()["detail"] == "Ce livre est actuellement emprunté"


# 6. Rendre l'emprunt d'un autre membre
def test_retour_emprunt_d_un_autre():
    reponse = client.post("/emprunts/E002/retour", params={"idMembre": "M003"})

    assert reponse.status_code == 403
    assert reponse.json()["detail"] == "Cet emprunt n'est pas le vôtre"


# 7. Stats avec une mauvaise clé : bloqué par la protection du routeur
def test_stats_mauvaise_cle():
    reponse = client.get("/stats", params={"cle": "mauvaise"})

    assert reponse.status_code == 401
    assert reponse.json()["detail"] == "Clé admin invalide"
