from __future__ import annotations
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from app.core.problem import AppError
from app.core.rbac import is_global_admin, is_receptionist, is_readonly_staff
from app.core.security import generate_opaque_token, hash_token
from app.models.tables import AccesoMiembro, Usuario, Visita, Externo, GrupoTrabajo
from app.schemas.access import AccessEvent, AccessHost, CurrentOccupancy, OccupancyItem
from app.schemas.invitations import QRCredential

QR_TTL_SECONDS=60

class AccessService:
    def __init__(self, db: Session): self.db=db

    async def _store_qr(self, token: str, subject_type: str, subject_id: str):
        r=__import__('app.core.redis',fromlist=['get_redis']).get_redis()
        await r.set(f"qr:{hash_token(token)}", __import__('json').dumps({'subjectType':subject_type,'subjectId':subject_id}), ex=QR_TTL_SECONDS, nx=True)

    async def _consume_qr(self, token: str):
        r=__import__('app.core.redis',fromlist=['get_redis']).get_redis()
        key=f"qr:{hash_token(token)}"
        raw=await r.get(key)
        if not raw: raise AppError(400,'Validation Error','QR inválido o expirado','QR_INVALID')
        await r.delete(key)
        return __import__('json').loads(raw)

    async def issue_member_credential(self, actor: Usuario):
        if not actor.estado_activo: raise AppError(403,'Forbidden','Cuenta inactiva','ACCOUNT_INACTIVE')
        token=generate_opaque_token(48)
        await self._store_qr(token,'MEMBER',actor.codigo)
        return QRCredential(qrToken=token, expiresAt=datetime.now(timezone.utc)+timedelta(seconds=QR_TTL_SECONDS), subjectType='MEMBER')

    async def issue_guest_credential(self, invitation_id: str):
        token=generate_opaque_token(48)
        await self._store_qr(token,'GUEST',invitation_id)
        return QRCredential(qrToken=token, expiresAt=datetime.now(timezone.utc)+timedelta(seconds=QR_TTL_SECONDS), subjectType='GUEST')

    def _member_open_access(self, user_id: str):
        return self.db.execute(select(AccesoMiembro).where(AccesoMiembro.codigo_usuario==user_id, AccesoMiembro.fecha_hora_salida.is_(None))).scalars().first()

    def _host(self, host_user_id: str | None):
        if not host_user_id: return None
        u=self.db.get(Usuario, host_user_id)
        if not u: return None
        return AccessHost(id=u.codigo, displayName=f"{u.nombres} {u.apellidos}", groupId=u.grupo_trabajo_id_grupo)

    async def scan(self, actor, qr_token: str, direction: str):
        if not (is_global_admin(actor) or is_receptionist(actor)):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        data=await self._consume_qr(qr_token)
        subject_type=data['subjectType']; subject_id=data['subjectId']
        if direction not in {'ENTRY','EXIT'}:
            raise AppError(400,'Validation Error','Dirección inválida','VALIDATION_ERROR')
        if subject_type=='MEMBER':
            return self._scan_member(subject_id, direction)
        return self._scan_guest(subject_id, direction)

    def _scan_member(self, user_id: str, direction: str):
        u=self.db.get(Usuario, user_id)
        if not u: raise AppError(404,'Not Found','Usuario no encontrado','NOT_FOUND')
        self.db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k,0))"), {'k':f"coworking:subject:MEMBER:{user_id}"})
        open_acc=self._member_open_access(user_id)
        if direction=='ENTRY':
            if not u.estado_activo: raise AppError(403,'Forbidden','Cuenta inactiva','ACCOUNT_INACTIVE')
            if open_acc: raise AppError(409,'Conflict','Ya está dentro','ALREADY_INSIDE')
            # NOAUT sanction blocks entry
            noaut=self.db.execute(text('''SELECT 1 FROM "Incidente" i JOIN "TipoFalta" tf ON tf.id_tipo_falta=i.id_tipo_falta WHERE i.id_usuario=:u AND i.id_estado_multa='EM01' AND (i.fin_sancion IS NULL OR i.fin_sancion>NOW()) AND tf.codigo='NOAUT' LIMIT 1'''), {'u':user_id}).first()
            if noaut: raise AppError(403,'Forbidden','Ingreso bloqueado por NOAUT','SANCTION_ACTIVE')
            now=datetime.utcnow()
            acc=AccesoMiembro(id_acceso=f"A-{uuid4().hex[:12].upper()}", codigo_usuario=user_id, fecha_hora_ingreso=now, fecha_hora_salida=None, estado='Abierto')
            self.db.add(acc); self.db.flush()
            return AccessEvent(accessId=acc.id_acceso,subjectType='MEMBER',subjectId=user_id,displayName=f"{u.nombres} {u.apellidos}",direction='ENTRY',occurredAt=now,entryAt=now,exitAt=None,host=None)
        # EXIT always allowed if open
        if not open_acc: raise AppError(409,'Conflict','No está dentro','NOT_INSIDE')
        now=datetime.utcnow(); open_acc.fecha_hora_salida=now; open_acc.estado='Cerrado'; self.db.add(open_acc); self.db.flush()
        return AccessEvent(accessId=open_acc.id_acceso,subjectType='MEMBER',subjectId=user_id,displayName=f"{u.nombres} {u.apellidos}",direction='EXIT',occurredAt=now,entryAt=open_acc.fecha_hora_ingreso,exitAt=now,host=None)

    def _scan_guest(self, invitation_id: str, direction: str):
        v=self.db.get(Visita, invitation_id)
        if not v: raise AppError(404,'Not Found','Invitación no encontrada','NOT_FOUND')
        ex=self.db.get(Externo, v.id_externo)
        host=self._host(v.id_usuario_anfitrion)
        name=f"{ex.nombres} {ex.apellidos}" if ex else invitation_id
        self.db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k,0))"), {'k':f"coworking:subject:GUEST:{invitation_id}"})
        if direction=='ENTRY':
            if v.estado not in {'Pendiente'}: raise AppError(409,'Conflict','Invitación no válida para ingreso','CONFLICT')
            meta=self.db.execute(text('SELECT valid_until FROM invitation_meta WHERE invitation_id=:id'),{'id':invitation_id}).mappings().first()
            valid_until=meta['valid_until'] if meta and meta['valid_until'] else (v.fecha_creacion+timedelta(hours=2))
            if datetime.utcnow() > valid_until: raise AppError(409,'Conflict','Invitación expirada','INVITATION_EXPIRED')
            host_user=self.db.get(Usuario, v.id_usuario_anfitrion)
            if not host_user or not host_user.estado_activo: raise AppError(403,'Forbidden','Host inactivo','FORBIDDEN')
            sanction=self.db.execute(text('''SELECT 1 FROM "Incidente" WHERE id_usuario=:u AND id_estado_multa='EM01' AND (fin_sancion IS NULL OR fin_sancion>NOW()) LIMIT 1'''),{'u':host_user.codigo}).first()
            if sanction: raise AppError(403,'Forbidden','Host sancionado','HOST_HAS_ACTIVE_SANCTION')
            now=datetime.utcnow(); v.estado='En curso'; v.fecha_hora_ingreso=now; self.db.add(v); self.db.flush()
            return AccessEvent(accessId=v.id_invitacion,subjectType='GUEST',subjectId=invitation_id,displayName=name,direction='ENTRY',occurredAt=now,entryAt=now,exitAt=None,host=host)
        # EXIT always allowed if open
        if v.estado!='En curso' or v.fecha_hora_ingreso is None: raise AppError(409,'Conflict','No está dentro','NOT_INSIDE')
        now=datetime.utcnow(); v.fecha_hora_salida=now; v.estado='Finalizada'; self.db.add(v); self.db.flush()
        return AccessEvent(accessId=v.id_invitacion,subjectType='GUEST',subjectId=invitation_id,displayName=name,direction='EXIT',occurredAt=now,entryAt=v.fecha_hora_ingreso,exitAt=now,host=host)

    def manual(self, actor, subject_type: str, subject_id: str, direction: str, reason: str):
        if not (is_global_admin(actor) or is_receptionist(actor)):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        if not reason: raise AppError(400,'Validation Error','Motivo requerido','VALIDATION_ERROR')
        if subject_type=='MEMBER': return self._scan_member(subject_id,direction)
        if subject_type=='GUEST': return self._scan_guest(subject_id,direction)
        raise AppError(400,'Validation Error','subjectType inválido','VALIDATION_ERROR')

    def current_occupancy(self, actor):
        if not (is_global_admin(actor) or is_receptionist(actor) or is_readonly_staff(actor)):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        members=self.db.execute(select(AccesoMiembro).where(AccesoMiembro.fecha_hora_salida.is_(None))).scalars().all()
        guests=self.db.execute(select(Visita).where(Visita.estado=='En curso', Visita.fecha_hora_salida.is_(None))).scalars().all()
        items=[]
        for a in members:
            u=self.db.get(Usuario,a.codigo_usuario); name=f"{u.nombres} {u.apellidos}" if u else a.codigo_usuario
            host=AccessHost(id=u.codigo,displayName=name,groupId=u.grupo_trabajo_id_grupo) if u else AccessHost(id=a.codigo_usuario,displayName=name,groupId='-')
            items.append(OccupancyItem(accessId=a.id_acceso,subjectType='MEMBER',displayName=name,entryAt=a.fecha_hora_ingreso,host=host))
        for v in guests:
            ex=self.db.get(Externo,v.id_externo); name=f"{ex.nombres} {ex.apellidos}" if ex else v.id_externo
            host=self._host(v.id_usuario_anfitrion) or AccessHost(id=v.id_usuario_anfitrion,displayName=v.id_usuario_anfitrion,groupId='-')
            items.append(OccupancyItem(accessId=v.id_invitacion,subjectType='GUEST',displayName=name,entryAt=v.fecha_hora_ingreso,host=host))
        return CurrentOccupancy(asOf=datetime.now(timezone.utc), totalMembers=len(members), totalGuests=len(guests), items=items)

    def list_events(self, actor, subject_type=None, subject_id=None):
        if subject_type=='MEMBER' and subject_id==actor.codigo:
            pass
        elif not (is_global_admin(actor) or is_receptionist(actor) or is_readonly_staff(actor)):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        events=[]
        mstmt=select(AccesoMiembro)
        if subject_type=='MEMBER' and subject_id: mstmt=mstmt.where(AccesoMiembro.codigo_usuario==subject_id)
        if subject_type!='GUEST':
            for a in self.db.execute(mstmt).scalars().all():
                u=self.db.get(Usuario,a.codigo_usuario); name=f"{u.nombres} {u.apellidos}" if u else a.codigo_usuario
                occurred=a.fecha_hora_salida or a.fecha_hora_ingreso
                direction='EXIT' if a.fecha_hora_salida else 'ENTRY'
                events.append(AccessEvent(accessId=a.id_acceso,subjectType='MEMBER',subjectId=a.codigo_usuario,displayName=name,direction=direction,occurredAt=occurred,entryAt=a.fecha_hora_ingreso,exitAt=a.fecha_hora_salida,host=None))
        vstmt=select(Visita)
        if subject_type=='GUEST' and subject_id: vstmt=vstmt.where(Visita.id_invitacion==subject_id)
        if subject_type!='MEMBER':
            for v in self.db.execute(vstmt).scalars().all():
                ex=self.db.get(Externo,v.id_externo); name=f"{ex.nombres} {ex.apellidos}" if ex else v.id_externo
                host=self._host(v.id_usuario_anfitrion)
                if v.fecha_hora_ingreso:
                    events.append(AccessEvent(accessId=v.id_invitacion+':IN',subjectType='GUEST',subjectId=v.id_invitacion,displayName=name,direction='ENTRY',occurredAt=v.fecha_hora_ingreso,entryAt=v.fecha_hora_ingreso,exitAt=v.fecha_hora_salida,host=host))
                if v.fecha_hora_salida:
                    entry_at = v.fecha_hora_ingreso or v.fecha_hora_salida
                    events.append(AccessEvent(accessId=v.id_invitacion+':OUT',subjectType='GUEST',subjectId=v.id_invitacion,displayName=name,direction='EXIT',occurredAt=v.fecha_hora_salida,entryAt=entry_at,exitAt=v.fecha_hora_salida,host=host))
        events.sort(key=lambda e: e.occurredAt, reverse=True)
        return events
