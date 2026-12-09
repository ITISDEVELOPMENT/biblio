from fastapi import FastAPI

from routeurs import apitest, livres, membres, emprunts, stats

app = FastAPI()

app.include_router(apitest.router)
app.include_router(livres.router)
app.include_router(livres.router_admin)
app.include_router(membres.router)
app.include_router(membres.router_admin)
app.include_router(emprunts.router)
app.include_router(stats.router)
