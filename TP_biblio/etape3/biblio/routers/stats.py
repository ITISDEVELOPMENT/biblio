from collections import Counter
from datetime import date

from fastapi import APIRouter, Depends

from biblio.config import TAILLE_TOP_LIVRES
from biblio.data import EMPRUNTS, LIVRES, MEMBRES
from biblio.dependencies import verifier_cle_admin
from biblio.models import Statistiques
from biblio.services.livres import trouver_livre

# Tout le groupe est réservé à l'admin
router = APIRouter(
    prefix="/stats",
    tags=["stats"],
    dependencies=[Depends(verifier_cle_admin)],
)


@router.get("", response_model=Statistiques)
def statistiques():
    compteur = Counter(e["idLivre"] for e in EMPRUNTS)
    top = []
    for id_livre, nb in compteur.most_common(TAILLE_TOP_LIVRES):
        livre = trouver_livre(id_livre)
        if livre is not None:  # un livre supprimé n'apparaît pas (comme avant)
            top.append({"titre": livre["titre"], "nb_emprunts": nb})

    en_cours = [e for e in EMPRUNTS if e["date_retour"] is None]
    en_retard = [e for e in en_cours if date.fromisoformat(e["date_retour_prevue"]) < date.today()]

    return {
        "nb_livres": len(LIVRES),
        "nb_membres": len(MEMBRES),
        "emprunts_en_cours": len(en_cours),
        "emprunts_en_retard": len(en_retard),
        "total_penalites": sum(m["penalite"] for m in MEMBRES),
        "top5": top,
    }
