from __future__ import annotations
from datetime import datetime
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from app.core.problem import AppError
from app.core.rbac import is_global_admin, is_readonly_staff, is_receptionist
from app.models.tables import Visita, Externo, Usuario, AccesoMiembro
from app.schemas.reports import ExternalLoansReportResponse, GuestEntriesReportItem, GuestEntriesReportResponse, PresenceItem, PresenceReportResponse, ReservationConflict, ReservationConflictsReportResponse

class ReportsService:
    def __init__(self, db: Session): self.db=db

    def guest_entries(self, actor, host_id: str, from_dt: datetime, to_dt: datetime):
        if not (is_global_admin(actor) or is_readonly_staff(actor) or actor.codigo==host_id):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        rows=self.db.execute(select(Visita).where(Visita.id_usuario_anfitrion==host_id, Visita.fecha_hora_ingreso.is_not(None), Visita.fecha_hora_ingreso>=from_dt.replace(tzinfo=None), Visita.fecha_hora_ingreso<=to_dt.replace(tzinfo=None))).scalars().all()
        items=[]
        for v in rows:
            ex=self.db.get(Externo,v.id_externo)
            items.append(GuestEntriesReportItem(invitationId=v.id_invitacion, guestName=f"{ex.nombres} {ex.apellidos}" if ex else v.id_externo, enteredAt=v.fecha_hora_ingreso, exitedAt=v.fecha_hora_salida))
        return GuestEntriesReportResponse(hostId=host_id, **{"from": from_dt, "to": to_dt}, totalEntries=len(items), items=items)

    def reservation_conflicts(self, actor, space_id: str, from_dt: datetime, to_dt: datetime):
        if not (is_global_admin(actor) or actor.id_rol in {'R03','R05'}):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        rows=self.db.execute(text('''
            SELECT id_reserva, id_espacio, fecha_hora_inicio, fecha_hora_fin
            FROM "ReservaEspacio"
            WHERE id_espacio=:space_id AND id_estado_reserva IN ('ER01','ER03','ER04')
              AND fecha_hora_inicio < :to_dt AND fecha_hora_fin > :from_dt
            ORDER BY fecha_hora_inicio
        '''), {'space_id':space_id,'from_dt':from_dt.replace(tzinfo=None),'to_dt':to_dt.replace(tzinfo=None)}).mappings().all()
        items=[]
        for i,a in enumerate(rows):
            conflicts=[]
            for j,b in enumerate(rows):
                if i==j: continue
                if a['fecha_hora_inicio'] < b['fecha_hora_fin'] and a['fecha_hora_fin'] > b['fecha_hora_inicio']:
                    conflicts.append(b['id_reserva'])
            items.append(ReservationConflict(reservationId=a['id_reserva'], spaceId=a['id_espacio'], startsAt=a['fecha_hora_inicio'], endsAt=a['fecha_hora_fin'], conflictsWith=conflicts))
        # report pairs/conflicts; return entries with conflicts list; if none return empty
        filtered=[i for i in items if i.conflictsWith]
        return ReservationConflictsReportResponse(spaceId=space_id, **{"from": from_dt, "to": to_dt}, items=filtered)

    def presence(self, actor, from_dt: datetime, to_dt: datetime):
        if not (is_global_admin(actor) or is_receptionist(actor) or actor.id_rol in {'R03','R05'}):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        items=[]
        members=self.db.execute(select(AccesoMiembro).where(AccesoMiembro.fecha_hora_ingreso <= to_dt.replace(tzinfo=None))).scalars().all()
        for a in members:
            exit_at=a.fecha_hora_salida
            if exit_at is not None and exit_at < from_dt.replace(tzinfo=None):
                continue
            u=self.db.get(Usuario,a.codigo_usuario)
            items.append(PresenceItem(subjectType='MEMBER',subjectId=a.codigo_usuario,fullName=f"{u.nombres} {u.apellidos}" if u else a.codigo_usuario,enteredAt=a.fecha_hora_ingreso,exitedAt=a.fecha_hora_salida))
        visits=self.db.execute(select(Visita).where(Visita.fecha_hora_ingreso.is_not(None), Visita.fecha_hora_ingreso <= to_dt.replace(tzinfo=None))).scalars().all()
        for v in visits:
            if v.fecha_hora_salida is not None and v.fecha_hora_salida < from_dt.replace(tzinfo=None):
                continue
            ex=self.db.get(Externo,v.id_externo)
            items.append(PresenceItem(subjectType='GUEST',subjectId=v.id_invitacion,fullName=f"{ex.nombres} {ex.apellidos}" if ex else v.id_externo,enteredAt=v.fecha_hora_ingreso,exitedAt=v.fecha_hora_salida))
        return PresenceReportResponse(**{"from": from_dt, "to": to_dt}, items=items)

    def external_loans(self, actor, group_id: str):
        from app.models.tables import MembresiaGrupo
        is_member=self.db.get(MembresiaGrupo, {'id_codgrupo':group_id,'codigo_usuario':actor.codigo})
        if not (is_global_admin(actor) or is_readonly_staff(actor) or is_member):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        total=self.db.execute(text('SELECT COUNT(*) FROM "Elemento" WHERE id_grupo_trabajo=:g'), {'g':group_id}).scalar() or 0
        ext=self.db.execute(text('''
            SELECT COUNT(DISTINCT p.id_elemento)
            FROM "Prestamo" p
            JOIN "Elemento" e ON e.id_elemento=p.id_elemento
            JOIN "Usuario" u ON u.codigo=p.id_usuario_solicitante
            WHERE e.id_grupo_trabajo=:g AND p.id_estado_prestamo='EP02' AND u.grupo_trabajo_id_grupo <> :g
        '''), {'g':group_id}).scalar() or 0
        percentage=(float(ext)/float(total)*100.0) if total else 0.0
        return ExternalLoansReportResponse(groupId=group_id,totalObjects=int(total),objectsLoanedExternally=int(ext),percentage=round(percentage,2))
