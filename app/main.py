from fastapi import FastAPI

from app.routeurs import accueil, emprunts, livres, membres, stats

app = FastAPI()

app.include_router(accueil.routeur)
app.include_router(livres.routeur)
app.include_router(livres.routeur_admin)
app.include_router(membres.routeur)
app.include_router(membres.routeur_admin)
app.include_router(emprunts.routeur)
app.include_router(stats.routeur)
