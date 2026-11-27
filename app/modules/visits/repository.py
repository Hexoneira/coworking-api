from sqlalchemy import func
from sqlalchemy.orm import Session

from app.modules.visits.models import Externo, Visita


class VisitsRepository:
    def __init__(self, db: Session):
        self.db = db

    def next_externo_id(self) -> str:
        count = self.db.query(func.count(Externo.codigo)).scalar() or 0
        return f"X{count + 1:03d}"

    def next_visita_id(self) -> str:
        count = self.db.query(func.count(Visita.id_invitacion)).scalar() or 0
        return f"VIS{count + 1:03d}"

    def create_externo(self, externo: Externo):
        self.db.add(externo)
        self.db.commit()
        self.db.refresh(externo)
        return externo

    def create_visita(self, visita: Visita):
        self.db.add(visita)
        self.db.commit()
        self.db.refresh(visita)
        return visita
