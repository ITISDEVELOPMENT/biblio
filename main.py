# Point d'entrée : garde la compatibilité avec `uvicorn main:app --reload`.
# Toute la logique est dans le package app/.
from app.main import app
