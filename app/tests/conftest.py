import copy
import pytest

from app import data

# Copie des données de départ pour les remettre avant chaque test
LIVRES_DEPART = copy.deepcopy(data.LIVRES)
MEMBRES_DEPART = copy.deepcopy(data.MEMBRES)
EMPRUNTS_DEPART = copy.deepcopy(data.EMPRUNTS)


@pytest.fixture(autouse=True)
def donnees_propres():
    data.LIVRES.clear()
    data.LIVRES.extend(copy.deepcopy(LIVRES_DEPART))
    data.MEMBRES.clear()
    data.MEMBRES.extend(copy.deepcopy(MEMBRES_DEPART))
    data.EMPRUNTS.clear()
    data.EMPRUNTS.extend(copy.deepcopy(EMPRUNTS_DEPART))
    yield
