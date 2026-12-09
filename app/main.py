from fastapi import FastAPI
from app.routeurs import livres, membres, emprunts, stats

app = FastAPI()

app.include_router(livres.routeur)
app.include_router(membres.routeur)
app.include_router(emprunts.routeur)
app.include_router(stats.routeur)


# Pour tester que l'API est vivante
@app.get("/", tags=["apiTest"])
def root():
    return {"message": "API Fonctionne bien!", "service": "api-biblio"}
