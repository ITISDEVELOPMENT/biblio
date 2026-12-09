from pydantic import BaseModel


class Message(BaseModel):
    message: str


class EtatApi(Message):
    service: str


class TopLivre(BaseModel):
    titre: str
    nb_emprunts: int


class Statistiques(BaseModel):
    nb_livres: int
    nb_membres: int
    emprunts_en_cours: int
    emprunts_en_retard: int
    total_penalites: float
    top5: list[TopLivre]
