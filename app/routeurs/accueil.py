from fastapi import APIRouter

routeur = APIRouter()


# Pour tester que l'API est vivante
@routeur.get("/", tags=["apiTest"])
def root():
    return {"message": "API Fonctionne bien!", "service": "api-biblio"}
