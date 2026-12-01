from __future__ import annotations
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from app.core.problem import AppError
from app.core.rbac import is_global_admin
from app.models.tables import ReservaEspacio, Espacio, EstadoReserva, Usuario
from app.schemas.reservations import CreateReservationRequest, Reservation, ReviewReservationRequest

STATUS_BY_ID={'ER01':'APPROVED','ER02':'CANCELLED','ER03':'PENDING','ER04':'APPROVED','ER05':'REJECTED'}
ID_BY_DECISION={'APPROVE':'ER04','REJECT':'ER05'}

def to_schema(r: ReservaEspacio, reason: str | None = None, created_at=None) -> Reservation:
    return Reservation(id=r.id_reserva, spaceId=r.id_espacio, requesterId=r.id_usuario, startsAt=r.fecha_hora_inicio, endsAt=r.fecha_hora_fin, attendeeCount=1, reason=reason, status=STATUS_BY_ID.get(r.id_estado_reserva,r.id_estado_reserva), reviewedBy=None, createdAt=created_at)

class ReservationsService:
    def __init__(self, db: Session): self.db=db

    def list_reservations(self, actor, requester_id=None, space_id=None, status=None):
        stmt=select(ReservaEspacio)
        if requester_id: stmt=stmt.where(ReservaEspacio.id_usuario==requester_id)
        if space_id: stmt=stmt.where(ReservaEspacio.id_espacio==space_id)
        rows=self.db.execute(stmt.order_by(ReservaEspacio.fecha_hora_inicio.desc())).scalars().all()
        out=[]
        for r in rows:
            reason, created_at = self._get_reason(r.id_reserva)
            s=to_schema(r, reason, created_at)
            if status and s.status!=status: continue
            if is_global_admin(actor) or actor.codigo==r.id_usuario or requester_id==actor.codigo:
                out.append(s)
            elif is_global_admin(actor):
                out.append(s)
        if is_global_admin(actor):
            return [to_schema(r, *self._get_reason(r.id_reserva)) for r in rows if not status or to_schema(r).status==status]
        return out

    def _get_reason(self, reservation_id: str):
        row=self.db.execute(text("SELECT reason, created_at FROM reservation_reason WHERE reservation_id=:id"), {'id':reservation_id}).mappings().first()
        return (row['reason'], row['created_at']) if row else (None, None)

    def _set_reason(self, reservation_id: str, reason: str):
        self.db.execute(text("INSERT INTO reservation_reason (reservation_id, reason, created_at) VALUES (:id,:reason,NOW()) ON CONFLICT (reservation_id) DO UPDATE SET reason=EXCLUDED.reason"), {'id':reservation_id,'reason':reason})

    def create(self, actor, payload: CreateReservationRequest):
        if payload.endsAt <= payload.startsAt:
            raise AppError(400,'Validation Error','Intervalo inválido','VALIDATION_ERROR',errors=[{'field':'endsAt','message':'Debe ser posterior a startsAt'}])
        space=self.db.get(Espacio, payload.spaceId)
        if not space: raise AppError(404,'Not Found','Espacio no encontrado','NOT_FOUND')
        # lock space
        self.db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k,0))"), {'k':f"coworking:space:{payload.spaceId}"})
        overlap=self.db.execute(text('''
            SELECT id_reserva FROM "ReservaEspacio"
            WHERE id_espacio=:space_id AND id_estado_reserva IN ('ER01','ER03','ER04')
              AND fecha_hora_inicio < :ends_at AND fecha_hora_fin > :starts_at
            LIMIT 1
        '''), {'space_id':payload.spaceId,'starts_at':payload.startsAt.replace(tzinfo=None),'ends_at':payload.endsAt.replace(tzinfo=None)}).first()
        if overlap:
            raise AppError(409,'Conflict','Solapamiento de reserva','RESERVATION_OVERLAP')
        rid=f"RES-{uuid4().hex[:12].upper()}"
        r=ReservaEspacio(id_reserva=rid, fecha_hora_inicio=payload.startsAt.replace(tzinfo=None), fecha_hora_fin=payload.endsAt.replace(tzinfo=None), id_usuario=actor.codigo, id_espacio=payload.spaceId, id_estado_reserva='ER03')
        self.db.add(r)
        self._set_reason(rid, payload.reason)
        self.db.flush()
        reason, created_at = self._get_reason(rid)
        return to_schema(r, reason, created_at)

    def get(self, actor, reservation_id: str):
        r=self.db.get(ReservaEspacio, reservation_id)
        if not r: raise AppError(404,'Not Found','Reserva no encontrada','NOT_FOUND')
        if not (is_global_admin(actor) or actor.codigo==r.id_usuario):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        reason, created_at = self._get_reason(r.id_reserva)
        return to_schema(r, reason, created_at)

    def review(self, actor, reservation_id: str, payload: ReviewReservationRequest):
        if not is_global_admin(actor): raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        r=self.db.get(ReservaEspacio, reservation_id)
        if not r: raise AppError(404,'Not Found','Reserva no encontrada','NOT_FOUND')
        if payload.decision not in ID_BY_DECISION: raise AppError(400,'Validation Error','Decisión inválida','VALIDATION_ERROR')
        self.db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k,0))"), {'k':f"coworking:space:{r.id_espacio}"})
        r.id_estado_reserva=ID_BY_DECISION[payload.decision]
        self.db.add(r); self.db.flush()
        reason, created_at = self._get_reason(r.id_reserva)
        return to_schema(r, reason, created_at)

    def cancel(self, actor, reservation_id: str):
        r=self.db.get(ReservaEspacio, reservation_id)
        if not r: raise AppError(404,'Not Found','Reserva no encontrada','NOT_FOUND')
        if not (is_global_admin(actor) or actor.codigo==r.id_usuario):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        r.id_estado_reserva='ER02'
        self.db.add(r); self.db.flush()
        reason, created_at = self._get_reason(r.id_reserva)
        return to_schema(r, reason, created_at)
