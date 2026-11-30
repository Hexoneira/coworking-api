from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.problem import AppError
from app.core.rbac import is_global_admin, is_readonly_staff, is_receptionist
from app.models.tables import AccesoMiembro, Externo, Usuario, Visita
from app.schemas.reports import (
    ExternalLoansReportResponse,
    GuestEntriesReportResponse,
    PresenceItem,
    PresenceReportResponse,
    ReservationConflict,
    ReservationConflictsReportResponse,
)


class ReportsService:
    def __init__(self, db: Session):
        self.db = db

    def guest_entries(self, actor, host_id: str, from_dt: datetime, to_dt: datetime):
        if not (is_global_admin(actor) or is_readonly_staff(actor) or actor.codigo == host_id):
            raise AppError(403, "Forbidden", "No autorizado", "FORBIDDEN")
        rows = self.db.execute(
            select(Visita).where(
                Visita.id_usuario_anfitrion == host_id,
                Visita.fecha_hora_ingreso.is_not(None),
                Visita.fecha_hora_ingreso >= from_dt.replace(tzinfo=None),
                Visita.fecha_hora_ingreso <= to_dt.replace(tzinfo=None),
            )
        ).scalars().all()
        return GuestEntriesReportResponse(
            hostId=host_id,
            from_=from_dt,
            to=to_dt,
            uniqueGuests=len({v.id_externo for v in rows}),
            totalEntries=len(rows),
        )

    def reservation_conflicts(self, actor, space_id: str, from_dt: datetime, to_dt: datetime):
        if not (is_global_admin(actor) or actor.id_rol in {"R03", "R05"}):
            raise AppError(403, "Forbidden", "No autorizado", "FORBIDDEN")
        rows = self.db.execute(
            text(
                """
                SELECT id_reserva, fecha_hora_inicio, fecha_hora_fin
                FROM "ReservaEspacio"
                WHERE id_espacio = :space_id
                  AND id_estado_reserva IN ('ER01', 'ER03', 'ER04')
                  AND fecha_hora_inicio < :to_dt
                  AND fecha_hora_fin > :from_dt
                ORDER BY fecha_hora_inicio
                """
            ),
            {
                "space_id": space_id,
                "from_dt": from_dt.replace(tzinfo=None),
                "to_dt": to_dt.replace(tzinfo=None),
            },
        ).mappings().all()

        items: list[ReservationConflict] = []
        for i, first in enumerate(rows):
            for second in rows[i + 1 :]:
                start = max(first["fecha_hora_inicio"], second["fecha_hora_inicio"])
                end = min(first["fecha_hora_fin"], second["fecha_hora_fin"])
                if start < end:
                    items.append(
                        ReservationConflict(
                            firstReservationId=first["id_reserva"],
                            secondReservationId=second["id_reserva"],
                            overlapStartsAt=start,
                            overlapEndsAt=end,
                        )
                    )
        return ReservationConflictsReportResponse(spaceId=space_id, items=items)

    def presence(self, actor, from_dt: datetime, to_dt: datetime):
        if not (is_global_admin(actor) or is_receptionist(actor) or is_readonly_staff(actor) or actor.id_rol in {"R03", "R05"}):
            raise AppError(403, "Forbidden", "No autorizado", "FORBIDDEN")
        start = from_dt.replace(tzinfo=None)
        end = to_dt.replace(tzinfo=None)
        items: list[PresenceItem] = []

        for access in self.db.execute(select(AccesoMiembro)).scalars().all():
            entry = access.fecha_hora_ingreso
            exit_at = access.fecha_hora_salida
            if entry is None or entry > end or (exit_at is not None and exit_at < start):
                continue
            user = self.db.get(Usuario, access.codigo_usuario)
            items.append(
                PresenceItem(
                    subjectType="MEMBER",
                    subjectId=access.codigo_usuario,
                    displayName=f"{user.nombres} {user.apellidos}" if user else access.codigo_usuario,
                    entryAt=entry,
                    exitAt=exit_at,
                    hostId=access.codigo_usuario,
                )
            )

        for visit in self.db.execute(select(Visita)).scalars().all():
            entry = visit.fecha_hora_ingreso
            exit_at = visit.fecha_hora_salida
            if entry is None or entry > end or (exit_at is not None and exit_at < start):
                continue
            guest = self.db.get(Externo, visit.id_externo)
            items.append(
                PresenceItem(
                    subjectType="GUEST",
                    subjectId=visit.id_invitacion,
                    displayName=f"{guest.nombres} {guest.apellidos}" if guest else visit.id_externo,
                    entryAt=entry,
                    exitAt=exit_at,
                    hostId=visit.id_usuario_anfitrion,
                )
            )

        return PresenceReportResponse(from_=from_dt, to=to_dt, items=items)

    def external_loans(self, actor, group_id: str):
        from app.models.tables import GrupoTrabajo, MembresiaGrupo

        group = self.db.get(GrupoTrabajo, group_id)
        if not group:
            raise AppError(404, "Not Found", "Grupo no encontrado", "NOT_FOUND")
        membership = self.db.get(MembresiaGrupo, {"id_codgrupo": group_id, "codigo_usuario": actor.codigo})
        if not (is_global_admin(actor) or is_readonly_staff(actor) or membership):
            raise AppError(403, "Forbidden", "No autorizado", "FORBIDDEN")

        total = self.db.execute(
            text('SELECT COUNT(*) FROM "Elemento" WHERE id_grupo_trabajo = :g'),
            {"g": group_id},
        ).scalar() or 0
        external = self.db.execute(
            text(
                """
                SELECT COUNT(DISTINCT p.id_elemento)
                FROM "Prestamo" p
                JOIN "Elemento" e ON e.id_elemento = p.id_elemento
                JOIN "Usuario" u ON u.codigo = p.id_usuario_solicitante
                WHERE e.id_grupo_trabajo = :g
                  AND p.id_estado_prestamo = 'EP02'
                  AND p.devolucion_real IS NULL
                  AND u.grupo_trabajo_id_grupo <> :g
                """
            ),
            {"g": group_id},
        ).scalar() or 0
        percentage = (float(external) / float(total) * 100.0) if total else 0.0
        return ExternalLoansReportResponse(
            groupId=group_id,
            totalInventory=int(total),
            externalLoanedObjects=int(external),
            percentage=f"{percentage:.2f}",
            calculatedAt=datetime.now(timezone.utc),
        )
