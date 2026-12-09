from fastapi import APIRouter

router = APIRouter(tags=["apiTest"])


# Pour tester que l'API est vivante
@router.get("/")
def root():
    return {"message": "API Fonctionne bien!", "service": "api-biblio"}
