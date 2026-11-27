from sqlalchemy import func
from sqlalchemy.orm import Session

from app.modules.reservations.models import Espacio, EstadoReserva, ReservaEspacio


class ReservationsRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_space(self, espacio_id: str):
        return self.db.query(Espacio).filter(Espacio.id_espacio == espacio_id).first()

    def get_estado(self, codigo: str):
        return self.db.query(EstadoReserva).filter(EstadoReserva.codigo == codigo).first()

    def next_id(self) -> str:
        count = self.db.query(func.count(ReservaEspacio.id_reserva)).scalar() or 0
        return f"RES{count + 1:03d}"

    def conflicts(self, espacio_id: str, inicio, fin):
        return (
            self.db.query(ReservaEspacio)
            .join(EstadoReserva, ReservaEspacio.id_estado_reserva == EstadoReserva.id_estado)
            .filter(
                ReservaEspacio.id_espacio == espacio_id,
                EstadoReserva.codigo.notin_(["CANC", "RECHAZ"]),
                ReservaEspacio.fecha_hora_inicio < fin,
                ReservaEspacio.fecha_hora_fin > inicio,
            )
            .all()
        )

    def create(self, reserva: ReservaEspacio):
        self.db.add(reserva)
        self.db.commit()
        self.db.refresh(reserva)
        return reserva
