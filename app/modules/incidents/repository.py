from sqlalchemy import func
from sqlalchemy.orm import Session

from app.modules.incidents.models import EstadoMulta, Incidente, TipoFalta


class IncidentsRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_tipo_falta(self, tipo_falta_id: str):
        return self.db.query(TipoFalta).filter(TipoFalta.id_tipo_falta == tipo_falta_id).first()

    def get_estado(self, codigo: str):
        return self.db.query(EstadoMulta).filter(EstadoMulta.codigo == codigo).first()

    def next_id(self) -> str:
        count = self.db.query(func.count(Incidente.id_multa)).scalar() or 0
        return f"MUL{count + 1:03d}"

    def create(self, incidente: Incidente):
        self.db.add(incidente)
        self.db.commit()
        self.db.refresh(incidente)
        return incidente
