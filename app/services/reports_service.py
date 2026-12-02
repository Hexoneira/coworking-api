from __future__ import annotations

from datetime import datetime, timezone

from app.core.problem import AppError
from app.core.rbac import is_global_admin, is_readonly_staff, is_receptionist
from app.repositories import groups_repo, reports_repo
from app.schemas.reports import (
    ExternalLoansReportResponse,
    GuestEntriesReportResponse,
    PresenceItem,
    PresenceReportResponse,
    ReservationConflict,
    ReservationConflictsReportResponse,
)


class ReportsService:
    def __init__(self, db):
        self.db = db

    def guest_entries(self, actor, host_id: str, from_dt: datetime, to_dt: datetime):
        if not (is_global_admin(actor) or is_readonly_staff(actor) or actor["codigo"] == host_id):
            raise AppError(403, "Forbidden", "No autorizado", "FORBIDDEN")
        rows = reports_repo.guest_entries(self.db, host_id, from_dt.replace(tzinfo=None), to_dt.replace(tzinfo=None))
        return GuestEntriesReportResponse(
            hostId=host_id,
            from_=from_dt,
            to=to_dt,
            uniqueGuests=len({r["id_externo"] for r in rows}),
            totalEntries=len(rows),
        )

    def reservation_conflicts(self, actor, space_id: str, from_dt: datetime, to_dt: datetime):
        if not (is_global_admin(actor) or actor["id_rol"] in {"R03", "R05"}):
            raise AppError(403, "Forbidden", "No autorizado", "FORBIDDEN")
        rows = reports_repo.blocking_reservations_of_space(self.db, space_id, from_dt.replace(tzinfo=None), to_dt.replace(tzinfo=None))
        items: list[ReservationConflict] = []
        for i, first in enumerate(rows):
            for second in rows[i + 1:]:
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
        if not (is_global_admin(actor) or is_receptionist(actor) or is_readonly_staff(actor) or actor["id_rol"] in {"R03", "R05"}):
            raise AppError(403, "Forbidden", "No autorizado", "FORBIDDEN")
        start = from_dt.replace(tzinfo=None)
        end = to_dt.replace(tzinfo=None)
        items: list[PresenceItem] = []

        for a in reports_repo.presence_members(self.db, start, end):
            items.append(
                PresenceItem(
                    subjectType="MEMBER",
                    subjectId=a["codigo_usuario"],
                    displayName=f"{a['nombres']} {a['apellidos']}" if a.get("nombres") else a["codigo_usuario"],
                    entryAt=a["fecha_hora_ingreso"],
                    exitAt=a["fecha_hora_salida"],
                    hostId=a["codigo_usuario"],
                )
            )

        for v in reports_repo.presence_guests(self.db, start, end):
            items.append(
                PresenceItem(
                    subjectType="GUEST",
                    subjectId=v["id_invitacion"],
                    displayName=f"{v['nombres']} {v['apellidos']}" if v.get("nombres") else v["id_externo"],
                    entryAt=v["fecha_hora_ingreso"],
                    exitAt=v["fecha_hora_salida"],
                    hostId=v["id_usuario_anfitrion"],
                )
            )

        return PresenceReportResponse(from_=from_dt, to=to_dt, items=items)

    def external_loans(self, actor, group_id: str):
        group = groups_repo.get_group(self.db, group_id)
        if not group:
            raise AppError(404, "Not Found", "Grupo no encontrado", "NOT_FOUND")
        membership = groups_repo.get_membership(self.db, group_id, actor["codigo"])
        if not (is_global_admin(actor) or is_readonly_staff(actor) or membership):
            raise AppError(403, "Forbidden", "No autorizado", "FORBIDDEN")

        total = reports_repo.group_inventory_total(self.db, group_id)
        external = reports_repo.group_external_loaned(self.db, group_id)
        percentage = (float(external) / float(total) * 100.0) if total else 0.0
        return ExternalLoansReportResponse(
            groupId=group_id,
            totalInventory=int(total),
            externalLoanedObjects=int(external),
            percentage=f"{percentage:.2f}",
            calculatedAt=datetime.now(timezone.utc),
        )
