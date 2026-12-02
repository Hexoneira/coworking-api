from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from app.core.problem import AppError
from app.core.rbac import is_global_admin, is_readonly_staff, is_receptionist
from app.repositories import incidents_repo, invitations_repo, loans_repo, users_repo
from app.schemas.incidents import Incident

STATUS_MAP = {'EM01': 'ACTIVE', 'EM02': 'SETTLED', 'EM03': 'UNDER_REVIEW', 'EM04': 'ANNULLED', 'EM05': 'ANNULLED'}
TYPE_BY_CODE = {'RETRASO': 'LATE_RETURN', 'CONDUCTA': 'CONDUCT', 'DANO': 'DAMAGE', 'PERD': 'LOSS', 'NOAUT': 'UNAUTHORIZED_ACCESS'}
CODE_BY_TYPE = {v: k for k, v in TYPE_BY_CODE.items()}
TYPE_ID = {'RETRASO': 'TF01', 'CONDUCTA': 'TF02', 'DANO': 'TF03', 'PERD': 'TF04', 'NOAUT': 'TF05'}


class IncidentsService:
    def __init__(self, db):
        self.db = db

    def _to_schema(self, i: dict) -> Incident:
        code = i.get("tipo_codigo") or i["id_tipo_falta"]
        basis = 'HOST' if i["id_visita_relacionada"] else 'DIRECT'
        return Incident(
            id=i["id_multa"],
            type=TYPE_BY_CODE.get(code, code),
            description=i["descripcion"],
            occurredAt=i["fecha_falta"],
            responsibleUserId=i["id_usuario"],
            responsibilityBasis=basis,
            status=STATUS_MAP.get(i["id_estado_multa"], i["id_estado_multa"]),
            sanctionEndsAt=i["fin_sancion"],
            relatedLoanId=i["id_prestamo_relacionado"],
            relatedInvitationId=i["id_visita_relacionada"],
            objectId=i["id_elemento_involucrado"],
            spaceId=i["id_espacio_involucrado"],
        )

    def list_incidents(self, actor, subject_user_id=None, status=None, active=None):
        rows = incidents_repo.list_incidents(self.db, subject_user_id=subject_user_id)
        out = []
        for i in rows:
            s = self._to_schema(i)
            if status and s.status != status:
                continue
            if active is True and not (s.status == 'ACTIVE' and (s.sanctionEndsAt is None or s.sanctionEndsAt > datetime.utcnow())):
                continue
            if is_global_admin(actor) or is_readonly_staff(actor) or is_receptionist(actor) or actor["codigo"] == i["id_usuario"]:
                out.append(s)
        return out

    def get(self, actor, incident_id: str):
        i = incidents_repo.get_incident(self.db, incident_id)
        if not i:
            raise AppError(404, 'Not Found', 'Incidente no encontrado', 'NOT_FOUND')
        if not (is_global_admin(actor) or is_readonly_staff(actor) or is_receptionist(actor) or actor["codigo"] == i["id_usuario"]):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        return self._to_schema(i)

    def create(self, actor, payload):
        if is_readonly_staff(actor):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        responsible = payload.responsibleUserId
        if payload.relatedInvitationId:
            v = invitations_repo.get_visita(self.db, payload.relatedInvitationId)
            if not v:
                raise AppError(404, 'Not Found', 'Visita no encontrada', 'NOT_FOUND')
            responsible = v["id_usuario_anfitrion"]
        elif payload.relatedLoanId:
            p = loans_repo.get_loan(self.db, payload.relatedLoanId)
            if not p:
                raise AppError(404, 'Not Found', 'Préstamo no encontrado', 'NOT_FOUND')
            responsible = p["id_usuario_solicitante"]
        if not responsible:
            raise AppError(400, 'Validation Error', 'responsibleUserId requerido', 'VALIDATION_ERROR')
        if not users_repo.get_user(self.db, responsible):
            raise AppError(404, 'Not Found', 'Usuario responsable no encontrado', 'NOT_FOUND')
        code = CODE_BY_TYPE.get(payload.type, payload.type)
        type_id = TYPE_ID.get(code)
        if not type_id:
            raise AppError(400, 'Validation Error', 'Tipo inválido', 'VALIDATION_ERROR')
        iid = f"M-{uuid4().hex[:12].upper()}"
        row = incidents_repo.insert_incident(self.db, {
            "id_multa": iid,
            "id_tipo_falta": type_id,
            "descripcion": payload.description,
            "fecha_falta": payload.occurredAt.replace(tzinfo=None),
            "fin_sancion": None,
            "id_usuario": responsible,
            "id_estado_multa": 'EM03',
            "id_prestamo_relacionado": payload.relatedLoanId,
            "id_visita_relacionada": payload.relatedInvitationId,
            "id_elemento_involucrado": payload.objectId,
            "id_espacio_involucrado": payload.spaceId,
        })
        return self._to_schema(row)

    def activate(self, actor, incident_id: str, sanction_ends_at):
        if not is_global_admin(actor):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        if not incidents_repo.get_incident(self.db, incident_id):
            raise AppError(404, 'Not Found', 'Incidente no encontrado', 'NOT_FOUND')
        row = incidents_repo.update_incident_state(self.db, incident_id, 'EM01', sanction_ends_at.replace(tzinfo=None) if sanction_ends_at else None)
        return self._to_schema(row)

    def settle(self, actor, incident_id: str):
        if not is_global_admin(actor):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        i = incidents_repo.get_incident(self.db, incident_id)
        if not i:
            raise AppError(404, 'Not Found', 'Incidente no encontrado', 'NOT_FOUND')
        row = incidents_repo.update_incident_state(self.db, incident_id, 'EM02', i["fin_sancion"])
        return self._to_schema(row)

    def annul(self, actor, incident_id: str):
        if not is_global_admin(actor):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        i = incidents_repo.get_incident(self.db, incident_id)
        if not i:
            raise AppError(404, 'Not Found', 'Incidente no encontrado', 'NOT_FOUND')
        row = incidents_repo.update_incident_state(self.db, incident_id, 'EM04', i["fin_sancion"])
        return self._to_schema(row)
