from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.core.problem import AppError
from app.core.rbac import is_global_admin, is_receptionist, is_readonly_staff
from app.core.security import generate_opaque_token, hash_token
from app.db.connection import lock_key
from app.repositories import access_repo, invitations_repo, users_repo
from app.schemas.access import AccessEvent, AccessHost, CurrentOccupancy, OccupancyItem
from app.schemas.invitations import QRCredential

QR_TTL_SECONDS = 60


class AccessService:
    def __init__(self, db):
        self.db = db

    async def _store_qr(self, token: str, subject_type: str, subject_id: str):
        r = __import__('app.core.redis', fromlist=['get_redis']).get_redis()
        await r.set(f"qr:{hash_token(token)}", __import__('json').dumps({'subjectType': subject_type, 'subjectId': subject_id}), ex=QR_TTL_SECONDS, nx=True)

    async def _consume_qr(self, token: str):
        r = __import__('app.core.redis', fromlist=['get_redis']).get_redis()
        key = f"qr:{hash_token(token)}"
        used_key = f"qr:used:{hash_token(token)}"
        raw = await r.get(key)
        if not raw:
            if await r.exists(used_key):
                raise AppError(409, 'Conflict', 'Credencial QR ya consumida', 'QR_REUSED')
            raise AppError(401, 'Authentication Required', 'Credencial QR inválida o expirada', 'QR_INVALID')
        await r.set(used_key, '1', ex=QR_TTL_SECONDS)
        await r.delete(key)
        return __import__('json').loads(raw)

    async def issue_member_credential(self, actor):
        if not actor["estado_activo"]:
            raise AppError(403, 'Forbidden', 'Cuenta inactiva', 'ACCOUNT_INACTIVE')
        token = generate_opaque_token(48)
        await self._store_qr(token, 'MEMBER', actor["codigo"])
        return QRCredential(qrToken=token, expiresAt=datetime.now(timezone.utc) + timedelta(seconds=QR_TTL_SECONDS), subjectType='MEMBER')

    async def issue_guest_credential(self, invitation_id: str):
        token = generate_opaque_token(48)
        await self._store_qr(token, 'GUEST', invitation_id)
        return QRCredential(qrToken=token, expiresAt=datetime.now(timezone.utc) + timedelta(seconds=QR_TTL_SECONDS), subjectType='GUEST')

    def _host(self, host_user_id: str | None):
        if not host_user_id:
            return None
        u = users_repo.get_user(self.db, host_user_id)
        if not u:
            return None
        return AccessHost(id=u["codigo"], displayName=f"{u['nombres']} {u['apellidos']}", groupId=u["grupo_trabajo_id_grupo"])

    async def scan(self, actor, qr_token: str, direction: str):
        if not (is_global_admin(actor) or is_receptionist(actor)):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        data = await self._consume_qr(qr_token)
        subject_type = data['subjectType']
        subject_id = data['subjectId']
        if direction not in {'ENTRY', 'EXIT'}:
            raise AppError(400, 'Validation Error', 'Dirección inválida', 'VALIDATION_ERROR')
        if subject_type == 'MEMBER':
            return self._scan_member(subject_id, direction)
        return self._scan_guest(subject_id, direction)

    def _scan_member(self, user_id: str, direction: str):
        u = users_repo.get_user(self.db, user_id)
        if not u:
            raise AppError(404, 'Not Found', 'Usuario no encontrado', 'NOT_FOUND')
        lock_key(self.db, f"coworking:subject:MEMBER:{user_id}")
        open_acc = access_repo.open_access_of_member(self.db, user_id)
        if direction == 'ENTRY':
            if not u["estado_activo"]:
                raise AppError(403, 'Forbidden', 'Cuenta inactiva', 'ACCOUNT_INACTIVE')
            if open_acc:
                raise AppError(409, 'Conflict', 'Ya está dentro', 'ALREADY_INSIDE')
            if access_repo.noaut_active_of_user(self.db, user_id):
                raise AppError(403, 'Forbidden', 'Ingreso bloqueado por NOAUT', 'SANCTION_ACTIVE')
            now = datetime.utcnow()
            acc = access_repo.insert_access(self.db, {
                "id_acceso": f"A-{uuid4().hex[:12].upper()}",
                "codigo_usuario": user_id,
                "fecha_hora_ingreso": now,
                "fecha_hora_salida": None,
                "estado": 'Abierto',
            })
            return AccessEvent(accessId=acc["id_acceso"], subjectType='MEMBER', subjectId=user_id, displayName=f"{u['nombres']} {u['apellidos']}", direction='ENTRY', occurredAt=now, entryAt=now, exitAt=None, host=None)
        if not open_acc:
            raise AppError(409, 'Conflict', 'No está dentro', 'NOT_INSIDE')
        now = datetime.utcnow()
        access_repo.close_access(self.db, open_acc["id_acceso"], now)
        return AccessEvent(accessId=open_acc["id_acceso"], subjectType='MEMBER', subjectId=user_id, displayName=f"{u['nombres']} {u['apellidos']}", direction='EXIT', occurredAt=now, entryAt=open_acc["fecha_hora_ingreso"], exitAt=now, host=None)

    def _scan_guest(self, invitation_id: str, direction: str):
        v = invitations_repo.get_visita(self.db, invitation_id)
        if not v:
            raise AppError(404, 'Not Found', 'Invitación no encontrada', 'NOT_FOUND')
        ex = invitations_repo.get_externo(self.db, v["id_externo"])
        host = self._host(v["id_usuario_anfitrion"])
        name = f"{ex['nombres']} {ex['apellidos']}" if ex else invitation_id
        lock_key(self.db, f"coworking:subject:GUEST:{invitation_id}")
        if direction == 'ENTRY':
            if v["estado"] not in {'Pendiente'}:
                raise AppError(409, 'Conflict', 'Invitación no válida para ingreso', 'CONFLICT')
            meta = invitations_repo.get_meta(self.db, invitation_id)
            valid_until = meta.get('valid_until') or (v["fecha_creacion"] + timedelta(hours=2))
            if datetime.utcnow() > valid_until:
                raise AppError(409, 'Conflict', 'Invitación expirada', 'INVITATION_EXPIRED')
            host_user = users_repo.get_user(self.db, v["id_usuario_anfitrion"])
            if not host_user or not host_user["estado_activo"]:
                raise AppError(403, 'Forbidden', 'Host inactivo', 'FORBIDDEN')
            if access_repo.any_active_sanction_of_user(self.db, host_user["codigo"]):
                raise AppError(403, 'Forbidden', 'Host sancionado', 'HOST_HAS_ACTIVE_SANCTION')
            now = datetime.utcnow()
            v["estado"] = 'En curso'
            v["fecha_hora_ingreso"] = now
            invitations_repo.update_visita(self.db, v)
            return AccessEvent(accessId=v["id_invitacion"], subjectType='GUEST', subjectId=invitation_id, displayName=name, direction='ENTRY', occurredAt=now, entryAt=now, exitAt=None, host=host)
        if v["estado"] != 'En curso' or v["fecha_hora_ingreso"] is None:
            raise AppError(409, 'Conflict', 'No está dentro', 'NOT_INSIDE')
        now = datetime.utcnow()
        v["fecha_hora_salida"] = now
        v["estado"] = 'Finalizada'
        invitations_repo.update_visita(self.db, v)
        return AccessEvent(accessId=v["id_invitacion"], subjectType='GUEST', subjectId=invitation_id, displayName=name, direction='EXIT', occurredAt=now, entryAt=v["fecha_hora_ingreso"], exitAt=now, host=host)

    def manual(self, actor, subject_type: str, subject_id: str, direction: str, reason: str):
        if not (is_global_admin(actor) or is_receptionist(actor)):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        if not reason:
            raise AppError(400, 'Validation Error', 'Motivo requerido', 'VALIDATION_ERROR')
        if subject_type == 'MEMBER':
            return self._scan_member(subject_id, direction)
        if subject_type == 'GUEST':
            return self._scan_guest(subject_id, direction)
        raise AppError(400, 'Validation Error', 'subjectType inválido', 'VALIDATION_ERROR')

    def current_occupancy(self, actor):
        if not (is_global_admin(actor) or is_receptionist(actor) or is_readonly_staff(actor)):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        members = access_repo.list_open_access(self.db)
        guests = access_repo.visitas_in_progress(self.db)
        items = []
        for a in members:
            name = f"{a['nombres']} {a['apellidos']}" if a.get("nombres") else a["codigo_usuario"]
            host = AccessHost(id=a["codigo_usuario"], displayName=name, groupId=a.get("grupo_trabajo_id_grupo") or '-')
            items.append(OccupancyItem(accessId=a["id_acceso"], subjectType='MEMBER', displayName=name, entryAt=a["fecha_hora_ingreso"], host=host))
        for v in guests:
            name = f"{v['ex_nombres']} {v['ex_apellidos']}" if v.get("ex_nombres") else v["id_externo"]
            host = AccessHost(id=v["id_usuario_anfitrion"], displayName=f"{v.get('host_nombres') or ''} {v.get('host_apellidos') or ''}".strip() or v["id_usuario_anfitrion"], groupId=v.get("host_grupo") or '-')
            items.append(OccupancyItem(accessId=v["id_invitacion"], subjectType='GUEST', displayName=name, entryAt=v["fecha_hora_ingreso"], host=host))
        return CurrentOccupancy(asOf=datetime.now(timezone.utc), totalMembers=len(members), totalGuests=len(guests), items=items)

    def list_events(self, actor, subject_type=None, subject_id=None):
        if subject_type == 'MEMBER' and subject_id == actor["codigo"]:
            pass
        elif not (is_global_admin(actor) or is_receptionist(actor) or is_readonly_staff(actor)):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        events = []
        if subject_type != 'GUEST':
            for a in access_repo.list_access(self.db, subject_id if subject_type == 'MEMBER' else None):
                name = f"{a['nombres']} {a['apellidos']}" if a.get("nombres") else a["codigo_usuario"]
                occurred = a["fecha_hora_salida"] or a["fecha_hora_ingreso"]
                direction = 'EXIT' if a["fecha_hora_salida"] else 'ENTRY'
                events.append(AccessEvent(accessId=a["id_acceso"], subjectType='MEMBER', subjectId=a["codigo_usuario"], displayName=name, direction=direction, occurredAt=occurred, entryAt=a["fecha_hora_ingreso"], exitAt=a["fecha_hora_salida"], host=None))
        if subject_type != 'MEMBER':
            for v in access_repo.visitas_with_names(self.db, subject_id if subject_type == 'GUEST' else None):
                name = f"{v['ex_nombres']} {v['ex_apellidos']}" if v.get("ex_nombres") else v["id_externo"]
                host = AccessHost(id=v["id_usuario_anfitrion"], displayName=f"{v.get('host_nombres') or ''} {v.get('host_apellidos') or ''}".strip() or v["id_usuario_anfitrion"], groupId=v.get("host_grupo") or '-')
                if v["fecha_hora_ingreso"]:
                    events.append(AccessEvent(accessId=v["id_invitacion"] + ':IN', subjectType='GUEST', subjectId=v["id_invitacion"], displayName=name, direction='ENTRY', occurredAt=v["fecha_hora_ingreso"], entryAt=v["fecha_hora_ingreso"], exitAt=v["fecha_hora_salida"], host=host))
                if v["fecha_hora_salida"]:
                    entry_at = v["fecha_hora_ingreso"] or v["fecha_hora_salida"]
                    events.append(AccessEvent(accessId=v["id_invitacion"] + ':OUT', subjectType='GUEST', subjectId=v["id_invitacion"], displayName=name, direction='EXIT', occurredAt=v["fecha_hora_salida"], entryAt=entry_at, exitAt=v["fecha_hora_salida"], host=host))
        events.sort(key=lambda e: e.occurredAt, reverse=True)
        return events
