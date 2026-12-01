from __future__ import annotations
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from app.core.problem import AppError
from app.core.rbac import is_global_admin, is_readonly_staff, is_receptionist
from app.core.security import generate_opaque_token, hash_token
from app.models.tables import Externo, Usuario, Visita, Espacio
from app.schemas.invitations import CreateInvitationRequest, Guest, GuestPass, GuestPassData, GuestPassInvitation, Invitation, QRCredential

INV_STATUS_MAP={'Pendiente':'SCHEDULED','En curso':'IN_PROGRESS','Finalizada':'COMPLETED','Expirada':'EXPIRED','Cancelada':'CANCELLED'}
INV_DB_MAP={v:k for k,v in INV_STATUS_MAP.items()}

class InvitationsService:
    def __init__(self, db: Session): self.db=db

    def _get_meta(self, invitation_id: str):
        row=self.db.execute(text('SELECT purpose, valid_until FROM invitation_meta WHERE invitation_id=:id'), {'id':invitation_id}).mappings().first()
        return dict(row) if row else {}

    def _set_meta(self, invitation_id: str, purpose: str | None, valid_until: datetime | None):
        self.db.execute(text('''
            INSERT INTO invitation_meta (invitation_id, purpose, valid_until, created_at)
            VALUES (:id,:purpose,:valid_until,NOW())
            ON CONFLICT (invitation_id) DO UPDATE SET purpose=COALESCE(EXCLUDED.purpose, invitation_meta.purpose), valid_until=COALESCE(EXCLUDED.valid_until, invitation_meta.valid_until)
        '''), {'id':invitation_id,'purpose':purpose,'valid_until':valid_until.replace(tzinfo=None) if valid_until else None})

    def _to_schema(self, v: Visita) -> Invitation:
        meta=self._get_meta(v.id_invitacion)
        ex=self.db.get(Externo, v.id_externo)
        guest=Guest(documentNumber=ex.codigo if ex else v.id_externo, firstName=ex.nombres if ex else 'Invitado', lastName=ex.apellidos if ex else '', email=ex.correo if ex and ex.correo else 'unknown@example.com', phone=ex.telefono if ex and ex.telefono else '0000000000')
        valid_until=meta.get('valid_until')
        if valid_until is None:
            valid_until = v.fecha_creacion + timedelta(hours=2)
        if valid_until.tzinfo is None:
            valid_until = valid_until.replace(tzinfo=timezone.utc)
        return Invitation(id=v.id_invitacion, hostId=v.id_usuario_anfitrion, guest=guest, spaceId=v.id_espacio, purpose=meta.get('purpose') or 'Visita', status=INV_STATUS_MAP.get(v.estado,v.estado), createdAt=v.fecha_creacion, validUntil=valid_until, entryAt=v.fecha_hora_ingreso, exitAt=v.fecha_hora_salida)

    def _has_active_sanction(self, user_id: str) -> bool:
        row=self.db.execute(text('''
            SELECT 1 FROM "Incidente" i
            WHERE i.id_usuario=:uid AND i.id_estado_multa='EM01' AND (i.fin_sancion IS NULL OR i.fin_sancion > NOW())
            LIMIT 1
        '''), {'uid':user_id}).first()
        return bool(row)

    def _ensure_host_can_invite(self, host_id: str):
        self.db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k,0))"), {'k':f"coworking:host:{host_id}"})
        host=self.db.get(Usuario, host_id)
        if not host or not host.estado_activo: raise AppError(403,'Forbidden','Host no válido','FORBIDDEN')
        if self._has_active_sanction(host_id):
            raise AppError(403,'Forbidden','Host con amonestación activa','HOST_HAS_ACTIVE_SANCTION')
        open_inv=self.db.execute(text('''SELECT 1 FROM "Visita" WHERE id_usuario_anfitrion=:h AND estado IN ('Pendiente','En curso') LIMIT 1'''), {'h':host_id}).first()
        if open_inv:
            raise AppError(409,'Conflict','Ya existe invitación abierta','OPEN_INVITATION_EXISTS')

    def list_invitations(self, actor, host_id=None, status=None):
        stmt=select(Visita)
        if host_id: stmt=stmt.where(Visita.id_usuario_anfitrion==host_id)
        rows=self.db.execute(stmt.order_by(Visita.fecha_creacion.desc())).scalars().all()
        out=[]
        for v in rows:
            inv=self._to_schema(v)
            if status and inv.status!=status: continue
            if is_global_admin(actor) or is_readonly_staff(actor) or is_receptionist(actor) or actor.codigo==v.id_usuario_anfitrion:
                out.append(inv)
        return out

    def get(self, actor, invitation_id: str):
        v=self.db.get(Visita, invitation_id)
        if not v: raise AppError(404,'Not Found','Invitación no encontrada','NOT_FOUND')
        if not (is_global_admin(actor) or is_readonly_staff(actor) or is_receptionist(actor) or actor.codigo==v.id_usuario_anfitrion):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        return self._to_schema(v)

    async def create(self, actor, payload: CreateInvitationRequest):
        if is_readonly_staff(actor) or is_receptionist(actor):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        self._ensure_host_can_invite(actor.codigo)
        space=self.db.get(Espacio, payload.spaceId)
        if not space: raise AppError(404,'Not Found','Espacio no encontrado','NOT_FOUND')
        guest=payload.guest
        ex=self.db.get(Externo, guest.documentNumber)
        if not ex:
            ex=Externo(codigo=guest.documentNumber,nombres=guest.firstName,apellidos=guest.lastName,correo=guest.email,telefono=guest.phone)
            self.db.add(ex)
        else:
            ex.nombres, ex.apellidos, ex.correo, ex.telefono = guest.firstName, guest.lastName, guest.email, guest.phone
            self.db.add(ex)
        vid=f"V-{uuid4().hex[:12].upper()}"
        now=datetime.now(timezone.utc)
        valid_until = now + timedelta(minutes=payload.validForMinutes)
        v=Visita(id_invitacion=vid, fecha_creacion=now, fecha_hora_ingreso=None, fecha_hora_salida=None, estado='Pendiente', id_usuario_anfitrion=actor.codigo, id_externo=ex.codigo, id_espacio=payload.spaceId)
        self.db.add(v)
        self._set_meta(vid, payload.purpose, valid_until)
        token=generate_opaque_token(48)
        await self._store_guest_pass_token(token, vid)
        self.db.flush()
        inv=self._to_schema(v)
        return GuestPass(invitation=GuestPassInvitation(id=inv.id,status=inv.status,validUntil=inv.validUntil), guestPassToken=token, guestPassPath='/pase/invitado')

    async def _store_guest_pass_token(self, token: str, invitation_id: str):
        r=__import__('app.core.redis',fromlist=['get_redis']).get_redis()
        await r.set(f"guestpass:{hash_token(token)}", invitation_id, ex=60*60*24)

    async def _revoke_guest_pass_for_invitation(self, invitation_id: str):
        # rotate by versioning; simple approach: store active token hash pointer
        r=__import__('app.core.redis',fromlist=['get_redis']).get_redis()
        await r.set(f"guestpass:active:{invitation_id}", "", ex=1)

    async def rotate_pass(self, actor, invitation_id: str):
        v=self.db.get(Visita, invitation_id)
        if not v: raise AppError(404,'Not Found','Invitación no encontrada','NOT_FOUND')
        if not (is_global_admin(actor) or actor.codigo==v.id_usuario_anfitrion): raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        token=generate_opaque_token(48)
        await self._store_guest_pass_token(token, invitation_id)
        # store active pointer for lookup invalidation
        r=__import__('app.core.redis',fromlist=['get_redis']).get_redis()
        await r.set(f"guestpass:active:{invitation_id}", hash_token(token), ex=60*60*24)
        inv=self._to_schema(v)
        return GuestPass(invitation=GuestPassInvitation(id=inv.id,status=inv.status,validUntil=inv.validUntil), guestPassToken=token, guestPassPath='/pase/invitado')

    def cancel(self, actor, invitation_id: str):
        v=self.db.get(Visita, invitation_id)
        if not v: raise AppError(404,'Not Found','Invitación no encontrada','NOT_FOUND')
        if not (is_global_admin(actor) or actor.codigo==v.id_usuario_anfitrion): raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        if v.estado=='En curso': raise AppError(409,'Conflict','Invitación en curso','CONFLICT')
        v.estado='Cancelada'; self.db.add(v); self.db.flush()
        return self._to_schema(v)

    def renew(self, actor, invitation_id: str, valid_until: datetime):
        v=self.db.get(Visita, invitation_id)
        if not v: raise AppError(404,'Not Found','Invitación no encontrada','NOT_FOUND')
        if actor.codigo!=v.id_usuario_anfitrion and not is_global_admin(actor): raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        if v.fecha_hora_ingreso is not None: raise AppError(409,'Conflict','Ya ingresó','CONFLICT')
        self._set_meta(invitation_id, None, valid_until)
        self.db.flush(); return self._to_schema(v)
