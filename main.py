"""Point d'entrée : crée l'application et branche les routeurs. Aucune logique ici.

Lancement : uvicorn main:app --reload
"""
from fastapi import FastAPI

from biblio.routers import emprunts, livres, membres, racine, stats

tags_metadata = [
    {"name": "livres", "description": "Catalogue : consultation (public) et gestion (admin, paramètre `cle`)."},
    {"name": "membres", "description": "Inscription (public) et consultation des membres (admin)."},
    {"name": "emprunts", "description": "Emprunts et retours du membre connecté (paramètre `idMembre`)."},
    {"name": "stats", "description": "Statistiques de la bibliothèque (admin)."},
    {"name": "apiTest", "description": "Vérifier que l'API répond."},
]

app = FastAPI(title="BiblioAPI", openapi_tags=tags_metadata)

app.include_router(racine.router)
app.include_router(livres.router)
app.include_router(livres.router_admin)
app.include_router(membres.router)
app.include_router(membres.router_admin)
app.include_router(emprunts.router)
app.include_router(stats.router)
