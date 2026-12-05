from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.core.problem import AppError
from app.core.rbac import is_global_admin, is_readonly_staff, is_receptionist
from app.core.security import generate_opaque_token, hash_token
from app.db.connection import lock_key
from app.repositories import invitations_repo, spaces_repo, users_repo
from app.schemas.invitations import (
    CreateInvitationRequest,
    Guest,
    GuestPass,
    GuestPassData,
    GuestPassInvitation,
    Invitation,
    QRCredential,
)

INV_STATUS_MAP = {'Pendiente': 'SCHEDULED', 'En curso': 'IN_PROGRESS', 'Finalizada': 'COMPLETED', 'Expirada': 'EXPIRED', 'Cancelada': 'CANCELLED'}


class InvitationsService:
    def __init__(self, db):
        self.db = db

    def _to_schema(self, v: dict) -> Invitation:
        meta = invitations_repo.get_meta(self.db, v["id_invitacion"])
        ex = invitations_repo.get_externo(self.db, v["id_externo"])
        guest = Guest(
            documentNumber=ex["codigo"] if ex else v["id_externo"],
            firstName=ex["nombres"] if ex else 'Invitado',
            lastName=ex["apellidos"] if ex else '',
            email=ex["correo"] if ex and ex["correo"] else 'unknown@example.com',
            phone=ex["telefono"] if ex and ex["telefono"] else '0000000000',
        )
        valid_until = meta.get('valid_until')
        if valid_until is None:
            valid_until = v["fecha_creacion"] + timedelta(hours=2)
        if valid_until.tzinfo is None:
            valid_until = valid_until.replace(tzinfo=timezone.utc)
        return Invitation(
            id=v["id_invitacion"],
            hostId=v["id_usuario_anfitrion"],
            guest=guest,
            spaceId=v["id_espacio"],
            purpose=meta.get('purpose') or 'Visita',
            status=INV_STATUS_MAP.get(v["estado"], v["estado"]),
            createdAt=v["fecha_creacion"],
            validUntil=valid_until,
            entryAt=v["fecha_hora_ingreso"],
            exitAt=v["fecha_hora_salida"],
        )

    def _ensure_host_can_invite(self, host_id: str):
        lock_key(self.db, f"coworking:host:{host_id}")
        host = users_repo.get_user(self.db, host_id)
        if not host or not host["estado_activo"]:
            raise AppError(403, 'Forbidden', 'Host no válido', 'FORBIDDEN')
        if invitations_repo.has_active_sanction(self.db, host_id):
            raise AppError(403, 'Forbidden', 'Host con amonestación activa', 'HOST_HAS_ACTIVE_SANCTION')
        if invitations_repo.open_invitation_of_host(self.db, host_id):
            raise AppError(409, 'Conflict', 'Ya existe invitación abierta', 'OPEN_INVITATION_EXISTS')

    def list_invitations(self, actor, host_id=None, status=None):
        rows = invitations_repo.list_visitas(self.db, host_id=host_id)
        out = []
        for v in rows:
            inv = self._to_schema(v)
            if status and inv.status != status:
                continue
            if is_global_admin(actor) or is_readonly_staff(actor) or is_receptionist(actor) or actor["codigo"] == v["id_usuario_anfitrion"]:
                out.append(inv)
        return out

    def get(self, actor, invitation_id: str):
        v = invitations_repo.get_visita(self.db, invitation_id)
        if not v:
            raise AppError(404, 'Not Found', 'Invitación no encontrada', 'NOT_FOUND')
        if not (is_global_admin(actor) or is_readonly_staff(actor) or is_receptionist(actor) or actor["codigo"] == v["id_usuario_anfitrion"]):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        return self._to_schema(v)

    async def create(self, actor, payload: CreateInvitationRequest):
        if is_readonly_staff(actor) or is_receptionist(actor):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        self._ensure_host_can_invite(actor["codigo"])
        space = spaces_repo.get_space(self.db, payload.spaceId)
        if not space:
            raise AppError(404, 'Not Found', 'Espacio no encontrado', 'NOT_FOUND')
        guest = payload.guest
        ex = invitations_repo.upsert_externo(self.db, {
            "codigo": guest.documentNumber,
            "nombres": guest.firstName,
            "apellidos": guest.lastName,
            "correo": guest.email,
            "telefono": guest.phone,
        })
        vid = f"V-{uuid4().hex[:12].upper()}"
        now = datetime.now(timezone.utc)
        valid_until = now + timedelta(minutes=payload.validForMinutes)
        row = invitations_repo.insert_visita(self.db, {
            "id_invitacion": vid,
            "fecha_creacion": now,
            "fecha_hora_ingreso": None,
            "fecha_hora_salida": None,
            "estado": 'Pendiente',
            "id_usuario_anfitrion": actor["codigo"],
            "id_externo": ex["codigo"],
            "id_espacio": payload.spaceId,
        })
        invitations_repo.upsert_meta(self.db, vid, payload.purpose, valid_until.replace(tzinfo=None))
        token = generate_opaque_token(48)
        await self._store_guest_pass_token(token, vid)
        inv = self._to_schema(row)
        return GuestPass(invitation=GuestPassInvitation(id=inv.id, status=inv.status, validUntil=inv.validUntil), guestPassToken=token, guestPassPath='/pase/invitado')

    async def _store_guest_pass_token(self, token: str, invitation_id: str):
        r = __import__('app.core.redis', fromlist=['get_redis']).get_redis()
        await r.set(f"guestpass:{hash_token(token)}", invitation_id, ex=60 * 60 * 24)

    async def rotate_pass(self, actor, invitation_id: str):
        v = invitations_repo.get_visita(self.db, invitation_id)
        if not v:
            raise AppError(404, 'Not Found', 'Invitación no encontrada', 'NOT_FOUND')
        if not (is_global_admin(actor) or actor["codigo"] == v["id_usuario_anfitrion"]):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        token = generate_opaque_token(48)
        await self._store_guest_pass_token(token, invitation_id)
        r = __import__('app.core.redis', fromlist=['get_redis']).get_redis()
        await r.set(f"guestpass:active:{invitation_id}", hash_token(token), ex=60 * 60 * 24)
        inv = self._to_schema(v)
        return GuestPass(invitation=GuestPassInvitation(id=inv.id, status=inv.status, validUntil=inv.validUntil), guestPassToken=token, guestPassPath='/pase/invitado')

    def cancel(self, actor, invitation_id: str):
        v = invitations_repo.get_visita(self.db, invitation_id)
        if not v:
            raise AppError(404, 'Not Found', 'Invitación no encontrada', 'NOT_FOUND')
        if not (is_global_admin(actor) or actor["codigo"] == v["id_usuario_anfitrion"]):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        if v["estado"] == 'En curso' and v["fecha_hora_ingreso"] is not None:
            raise AppError(409, 'Conflict', 'Invitación en curso', 'CONFLICT')
        v["estado"] = 'Cancelada'
        row = invitations_repo.update_visita(self.db, v)
        return self._to_schema(row)

    def renew(self, actor, invitation_id: str, valid_until: datetime):
        v = invitations_repo.get_visita(self.db, invitation_id)
        if not v:
            raise AppError(404, 'Not Found', 'Invitación no encontrada', 'NOT_FOUND')
        if actor["codigo"] != v["id_usuario_anfitrion"] and not is_global_admin(actor):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        if v["fecha_hora_ingreso"] is not None:
            raise AppError(409, 'Conflict', 'Ya ingresó', 'CONFLICT')
        invitations_repo.upsert_meta(self.db, invitation_id, None, valid_until.replace(tzinfo=None))
        return self._to_schema(v)
