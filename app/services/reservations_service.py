from __future__ import annotations

from uuid import uuid4

from app.core.problem import AppError
from app.core.rbac import is_global_admin
from app.db.connection import lock_key
from app.repositories import access_repo, reservations_repo, spaces_repo
from app.schemas.reservations import CreateReservationRequest, Reservation, ReviewReservationRequest

STATUS_BY_ID = {'ER01': 'APPROVED', 'ER02': 'CANCELLED', 'ER03': 'PENDING', 'ER04': 'APPROVED', 'ER05': 'REJECTED'}
ID_BY_DECISION = {'APPROVE': 'ER04', 'REJECT': 'ER05'}


def to_schema(r: dict, reason: str | None = None, created_at=None) -> Reservation:
    return Reservation(
        id=r["id_reserva"],
        spaceId=r["id_espacio"],
        requesterId=r["id_usuario"],
        startsAt=r["fecha_hora_inicio"],
        endsAt=r["fecha_hora_fin"],
        attendeeCount=1,
        reason=reason,
        status=STATUS_BY_ID.get(r["id_estado_reserva"], r["id_estado_reserva"]),
        reviewedBy=None,
        createdAt=created_at,
    )


class ReservationsService:
    def __init__(self, db):
        self.db = db

    def _get_reason(self, reservation_id: str):
        row = reservations_repo.get_reason(self.db, reservation_id)
        return (row["reason"], row["created_at"]) if row else (None, None)

    def list_reservations(self, actor, requester_id=None, space_id=None, status=None):
        rows = reservations_repo.list_reservations(self.db, requester_id=requester_id, space_id=space_id)
        out = []
        for r in rows:
            reason, created_at = self._get_reason(r["id_reserva"])
            s = to_schema(r, reason, created_at)
            if status and s.status != status:
                continue
            if is_global_admin(actor) or actor["codigo"] == r["id_usuario"] or requester_id == actor["codigo"]:
                out.append(s)
        if is_global_admin(actor):
            return [to_schema(r, *self._get_reason(r["id_reserva"])) for r in rows if not status or to_schema(r).status == status]
        return out

    def create(self, actor, payload: CreateReservationRequest):
        if payload.endsAt <= payload.startsAt:
            raise AppError(400, 'Validation Error', 'Intervalo inválido', 'VALIDATION_ERROR', errors=[{'field': 'endsAt', 'message': 'Debe ser posterior a startsAt'}])
        space = spaces_repo.get_space(self.db, payload.spaceId)
        if not space:
            raise AppError(404, 'Not Found', 'Espacio no encontrado', 'NOT_FOUND')
        lock_key(self.db, f"coworking:space:{payload.spaceId}")
        if access_repo.any_active_sanction_of_user(self.db, actor["codigo"]):
            raise AppError(403, 'Forbidden', 'Amonestación activa bloquea reservas', 'ACTIVE_SANCTION')
        overlap = reservations_repo.overlapping_reservation(
            self.db,
            payload.spaceId,
            payload.startsAt.replace(tzinfo=None),
            payload.endsAt.replace(tzinfo=None),
        )
        if overlap:
            raise AppError(409, 'Conflict', 'Solapamiento de reserva', 'RESERVATION_OVERLAP')
        rid = f"RES-{uuid4().hex[:12].upper()}"
        row = reservations_repo.insert_reservation(self.db, {
            "id_reserva": rid,
            "fecha_hora_inicio": payload.startsAt.replace(tzinfo=None),
            "fecha_hora_fin": payload.endsAt.replace(tzinfo=None),
            "id_usuario": actor["codigo"],
            "id_espacio": payload.spaceId,
            "id_estado_reserva": 'ER03',
        })
        reservations_repo.upsert_reason(self.db, rid, payload.reason)
        reason, created_at = self._get_reason(rid)
        return to_schema(row, reason, created_at)

    def get(self, actor, reservation_id: str):
        r = reservations_repo.get_reservation(self.db, reservation_id)
        if not r:
            raise AppError(404, 'Not Found', 'Reserva no encontrada', 'NOT_FOUND')
        if not (is_global_admin(actor) or actor["codigo"] == r["id_usuario"]):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        reason, created_at = self._get_reason(r["id_reserva"])
        return to_schema(r, reason, created_at)

    def review(self, actor, reservation_id: str, payload: ReviewReservationRequest):
        if not is_global_admin(actor):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        r = reservations_repo.get_reservation(self.db, reservation_id)
        if not r:
            raise AppError(404, 'Not Found', 'Reserva no encontrada', 'NOT_FOUND')
        if payload.decision not in ID_BY_DECISION:
            raise AppError(400, 'Validation Error', 'Decisión inválida', 'VALIDATION_ERROR')
        lock_key(self.db, f"coworking:space:{r['id_espacio']}")
        row = reservations_repo.update_reservation_status(self.db, reservation_id, ID_BY_DECISION[payload.decision])
        reason, created_at = self._get_reason(r["id_reserva"])
        return to_schema(row, reason, created_at)

    def cancel(self, actor, reservation_id: str):
        r = reservations_repo.get_reservation(self.db, reservation_id)
        if not r:
            raise AppError(404, 'Not Found', 'Reserva no encontrada', 'NOT_FOUND')
        if not (is_global_admin(actor) or actor["codigo"] == r["id_usuario"]):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        row = reservations_repo.update_reservation_status(self.db, reservation_id, 'ER02')
        reason, created_at = self._get_reason(r["id_reserva"])
        return to_schema(row, reason, created_at)
