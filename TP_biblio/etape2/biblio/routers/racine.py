from fastapi import APIRouter

from biblio.models import EtatApi

router = APIRouter(tags=["apiTest"])


# Pour tester que l'API est vivante
@router.get("/", response_model=EtatApi)
def root():
    return {"message": "API Fonctionne bien!", "service": "api-biblio"}
