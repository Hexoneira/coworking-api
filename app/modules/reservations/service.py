from datetime import datetime

from sqlalchemy.orm import Session

from app.core.exceptions import AppException, not_found
from app.modules.reservations.models import ReservaEspacio
from app.modules.reservations.repository import ReservationsRepository


def as_naive(dt: datetime) -> datetime:
    if dt.tzinfo:
        return dt.replace(tzinfo=None)
    return dt


class ReservationsService:
    def __init__(self, db: Session):
        self.repo = ReservationsRepository(db)

    def request_reservation(self, user_codigo: str, payload):
        inicio = as_naive(payload.fecha_inicio)
        fin = as_naive(payload.fecha_fin)
        if fin <= inicio:
            raise AppException(400, "Rango de fechas inválido", "VALIDATION_ERROR")
        espacio = self.repo.get_space(payload.espacio_id)
        if not espacio:
            raise not_found("Espacio no encontrado")

        conflicts = self.repo.conflicts(payload.espacio_id, inicio, fin)
        if conflicts:
            raise AppException(400, "El espacio está reservado en ese horario", "SCHEDULE_CONFLICT", conflicts=[c.id_reserva for c in conflicts])

        estado = self.repo.get_estado("PEND") or self.repo.get_estado("PENDIENTE")
        if not estado:
            raise AppException(500, "Configuración de estados inválida", "CONFIG_ERROR")

        reserva = ReservaEspacio(
            id_reserva=self.repo.next_id(),
            fecha_hora_inicio=inicio,
            fecha_hora_fin=fin,
            id_usuario=user_codigo,
            id_espacio=espacio.id_espacio,
            id_estado_reserva=estado.id_estado,
        )
        self.repo.create(reserva)
        return {
            "id_reserva": reserva.id_reserva,
            "espacio": {"id_espacio": espacio.id_espacio, "nombre": espacio.nombre},
            "fecha_inicio": inicio.isoformat() + "Z",
            "fecha_fin": fin.isoformat() + "Z",
            "estado": "PENDIENTE",
        }
