from __future__ import annotations
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.core.auth import global_role
from app.core.problem import AppError
from app.core.rbac import is_global_admin, is_readonly_staff
from app.models.tables import GrupoTrabajo, MembresiaGrupo, HistoricoMembresia, Usuario
from app.schemas.groups import CreateGroupRequest, Group, GroupAdministrator, Membership, MembershipHistorySegment, UpdateGroupRequest, CreateMembershipRequest, UpdateMembershipRequest

ROLE_TO_ID = {"GLOBAL_ADMIN":"R01","MEMBER":"R02","AUDITOR":"R03","GROUP_ADMIN":"R04","SUPERVISOR":"R05","RECEPTIONIST":"R06"}
ID_TO_ROLE = {v:k for k,v in ROLE_TO_ID.items()}


def group_to_schema(g: GrupoTrabajo, admin_count: int = 0) -> Group:
    return Group(id=g.id_grupo, name=g.nombre, description=g.descripcion, active=bool(g.estado_activo), adminCount=admin_count, createdAt=g.fecha_creacion)


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _period_now():
    now=datetime.now()
    q=(now.month-1)//3+1
    return f"{now.year}-{q}"


def _map_membership_status(raw: str | None) -> str:
    if not raw:
        return 'ENDED'
    val = raw.lower()
    if val == 'activo':
        return 'ACTIVE'
    if val in ('inactivo', 'suspendido'):
        return 'SUSPENDED'
    return 'ENDED'


def _historical_group_role(hist: HistoricoMembresia) -> str:
    return 'GROUP_ADMIN' if hist.id_rol == 'R04' else 'MEMBER'


def _current_group_role(user: Usuario, membership: MembresiaGrupo | None) -> str:
    gr = global_role(user)
    if gr == 'GLOBAL_ADMIN':
        return 'GROUP_ADMIN'
    if gr == 'GROUP_ADMIN' and membership and (membership.estado or '').lower() == 'activo':
        return 'GROUP_ADMIN'
    return 'MEMBER'


class GroupsService:
    def __init__(self, db: Session):
        self.db = db

    def _admin_count(self, group_id: str) -> int:
        rows = self.db.execute(select(MembresiaGrupo, Usuario).join(Usuario, Usuario.codigo==MembresiaGrupo.codigo_usuario).where(MembresiaGrupo.id_codgrupo==group_id, MembresiaGrupo.estado=='activo')).all()
        count=0
        for m,u in rows:
            if global_role(u)=='GROUP_ADMIN' or global_role(u)=='GLOBAL_ADMIN':
                # count actual group admins; global admin can be initial admin but spec says group administrators
                pass
            if global_role(u)=='GROUP_ADMIN':
                count+=1
        return count

    def list_groups(self, actor: Usuario, include_inactive=False):
        stmt=select(GrupoTrabajo)
        if not (is_global_admin(actor) or is_readonly_staff(actor) or include_inactive is False):
            pass
        if not (is_global_admin(actor) or is_readonly_staff(actor)):
            stmt=stmt.where(GrupoTrabajo.estado_activo==True)
        groups=self.db.execute(stmt.order_by(GrupoTrabajo.id_grupo)).scalars().all()
        return [group_to_schema(g,self._admin_count(g.id_grupo)) for g in groups]

    def create_group(self, actor: Usuario, payload: CreateGroupRequest):
        if not is_global_admin(actor): raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        if self.db.get(GrupoTrabajo, payload.name) or self.db.execute(select(GrupoTrabajo).where(GrupoTrabajo.nombre==payload.name)).scalar_one_or_none():
            pass
        gid = f"G-{uuid4().hex[:8].upper()}"
        g = GrupoTrabajo(id_grupo=gid, nombre=payload.name, descripcion=payload.description, fecha_creacion=_now(), estado_activo=True)
        self.db.add(g)
        admin = self.db.get(Usuario, payload.initialAdminUserId)
        if not admin: raise AppError(404,'Not Found','Usuario no encontrado','NOT_FOUND')
        # set membership and role
        admin.grupo_trabajo_id_grupo = gid
        if global_role(admin) not in {'GLOBAL_ADMIN'}:
            admin.id_rol = 'R04'
        self.db.add(admin)
        m = self.db.get(MembresiaGrupo, {'id_codgrupo': gid, 'codigo_usuario': admin.codigo})
        if not m:
            self.db.add(MembresiaGrupo(id_codgrupo=gid, codigo_usuario=admin.codigo, estado='activo', periodo=_period_now()))
        else:
            m.estado='activo'; self.db.add(m)
        self.db.add(HistoricoMembresia(id_historico=f"HM-{uuid4().hex[:12]}", codigo_usuario=admin.codigo, id_grupo=gid, id_rol=admin.id_rol, fecha_ingreso=_now(), fecha_fin=None, estado='activo'))
        self.db.flush()
        return group_to_schema(g, 1 if global_role(admin)=='GROUP_ADMIN' else 0)

    def get_group(self, group_id: str):
        g=self.db.get(GrupoTrabajo, group_id)
        if not g: raise AppError(404,'Not Found','Grupo no encontrado','NOT_FOUND')
        return group_to_schema(g,self._admin_count(group_id))

    def patch_group(self, actor: Usuario, group_id: str, payload: UpdateGroupRequest):
        if not is_global_admin(actor): raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        g=self.db.get(GrupoTrabajo, group_id)
        if not g: raise AppError(404,'Not Found','Grupo no encontrado','NOT_FOUND')
        if payload.name is not None: g.nombre=payload.name
        if payload.description is not None: g.descripcion=payload.description
        if payload.active is not None: g.estado_activo=payload.active
        self.db.add(g); self.db.flush()
        return group_to_schema(g,self._admin_count(group_id))

    def list_administrators(self, actor: Usuario, group_id: str, at: datetime | None = None):
        g=self.db.get(GrupoTrabajo, group_id)
        if not g: raise AppError(404,'Not Found','Grupo no encontrado','NOT_FOUND')
        if not (is_global_admin(actor) or is_readonly_staff(actor) or self._is_group_member(actor, group_id)):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        if at is None:
            rows=self.db.execute(select(MembresiaGrupo, Usuario).join(Usuario, Usuario.codigo==MembresiaGrupo.codigo_usuario).where(MembresiaGrupo.id_codgrupo==group_id, MembresiaGrupo.estado=='activo')).all()
            admins=[]
            for m,u in rows:
                if global_role(u)=='GROUP_ADMIN':
                    admins.append(GroupAdministrator(userId=u.codigo, userName=f"{u.nombres} {u.apellidos}", groupRole='GROUP_ADMIN', since=None))
            return admins
        # historical at
        rows=self.db.execute(select(HistoricoMembresia).where(HistoricoMembresia.id_grupo==group_id)).scalars().all()
        admins=[]
        for h in rows:
            start=h.fecha_ingreso; end=h.fecha_fin
            if start<=at and (end is None or end>at) and h.id_rol=='R04' and h.estado=='activo':
                u=self.db.get(Usuario,h.codigo_usuario)
                if u:
                    admins.append(GroupAdministrator(userId=u.codigo, userName=f"{u.nombres} {u.apellidos}", groupRole='GROUP_ADMIN', since=start))
        return admins

    def _is_group_member(self, user: Usuario, group_id: str):
        m=self.db.get(MembresiaGrupo, {'id_codgrupo':group_id,'codigo_usuario':user.codigo})
        return bool(m and (m.estado or '').lower()=='activo')

    def list_memberships(self, actor: Usuario, group_id: str, status: str | None = None):
        if not (is_global_admin(actor) or is_readonly_staff(actor) or self._is_group_admin_for(actor, group_id)):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        stmt=select(MembresiaGrupo, Usuario).join(Usuario, Usuario.codigo==MembresiaGrupo.codigo_usuario).where(MembresiaGrupo.id_codgrupo==group_id)
        if status:
            stmt=stmt.where(MembresiaGrupo.estado==status.lower())
        rows=self.db.execute(stmt).all()
        out=[]
        for m,u in rows:
            hist = self.db.execute(select(HistoricoMembresia).where(HistoricoMembresia.id_grupo==group_id, HistoricoMembresia.codigo_usuario==u.codigo).order_by(HistoricoMembresia.fecha_ingreso)).scalars().first()
            out.append(Membership(
                userId=u.codigo, groupId=group_id,
                groupRole=_current_group_role(u, m),
                status=_map_membership_status(m.estado),
                period=m.periodo,
                fechaIngreso=hist.fecha_ingreso if hist else None,
                fechaFin=hist.fecha_fin if hist else None
            ))
        return out

    def _is_group_admin_for(self, actor: Usuario, group_id: str):
        return global_role(actor)=='GROUP_ADMIN' and self._is_group_member(actor, group_id)

    def create_membership(self, actor: Usuario, group_id: str, payload: CreateMembershipRequest):
        if not (is_global_admin(actor) or self._is_group_admin_for(actor, group_id)):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        g=self.db.get(GrupoTrabajo, group_id)
        if not g or not g.estado_activo: raise AppError(404,'Not Found','Grupo no encontrado','NOT_FOUND')
        u=self.db.get(Usuario, payload.userId)
        if not u: raise AppError(404,'Not Found','Usuario no encontrado','NOT_FOUND')
        # max one active membership rule (version decision)
        active = self.db.execute(select(MembresiaGrupo).where(MembresiaGrupo.codigo_usuario==u.codigo, MembresiaGrupo.estado=='activo')).scalars().all()
        if any(m.id_codgrupo != group_id for m in active):
            raise AppError(409,'Conflict','Usuario ya tiene membresía activa','CONFLICT')
        if payload.groupRole == 'GROUP_ADMIN':
            admin_count=self._admin_count(group_id)
            if admin_count >= 2:
                raise AppError(409,'Conflict','Grupo ya tiene dos administradores','CONFLICT')
            if global_role(u) != 'GLOBAL_ADMIN': u.id_rol='R04'
        else:
            if global_role(u) != 'GLOBAL_ADMIN': u.id_rol='R02'
        u.grupo_trabajo_id_grupo=group_id
        self.db.add(u)
        m=self.db.get(MembresiaGrupo, {'id_codgrupo':group_id,'codigo_usuario':u.codigo})
        if not m:
            m=MembresiaGrupo(id_codgrupo=group_id,codigo_usuario=u.codigo,estado='activo',periodo=payload.period)
            self.db.add(m)
        else:
            m.estado='activo'; m.periodo=payload.period; self.db.add(m)
        self.db.add(HistoricoMembresia(id_historico=f"HM-{uuid4().hex[:12]}", codigo_usuario=u.codigo, id_grupo=group_id, id_rol=u.id_rol, fecha_ingreso=_now(), fecha_fin=None, estado='activo'))
        self.db.flush()
        return Membership(userId=u.codigo, groupId=group_id, groupRole=_current_group_role(u, m), status='ACTIVE', period=m.periodo, fechaIngreso=_now(), fechaFin=None)

    def get_membership(self, actor: Usuario, group_id: str, user_id: str):
        if not (actor.codigo==user_id or is_global_admin(actor) or is_readonly_staff(actor) or self._is_group_admin_for(actor, group_id)):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        m=self.db.get(MembresiaGrupo, {'id_codgrupo':group_id,'codigo_usuario':user_id})
        if not m: raise AppError(404,'Not Found','Membresía no encontrada','NOT_FOUND')
        u=self.db.get(Usuario, user_id)
        hist = self.db.execute(select(HistoricoMembresia).where(HistoricoMembresia.id_grupo==group_id, HistoricoMembresia.codigo_usuario==user_id).order_by(HistoricoMembresia.fecha_ingreso)).scalars().first()
        return Membership(
            userId=user_id, groupId=group_id,
            groupRole=_current_group_role(u, m) if u else 'MEMBER',
            status=_map_membership_status(m.estado),
            period=m.periodo,
            fechaIngreso=hist.fecha_ingreso if hist else None,
            fechaFin=hist.fecha_fin if hist else None
        )

    def patch_membership(self, actor: Usuario, group_id: str, user_id: str, payload: UpdateMembershipRequest):
        if not (is_global_admin(actor) or self._is_group_admin_for(actor, group_id)):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        m=self.db.get(MembresiaGrupo, {'id_codgrupo':group_id,'codigo_usuario':user_id})
        u=self.db.get(Usuario, user_id)
        if not m or not u: raise AppError(404,'Not Found','Membresía no encontrada','NOT_FOUND')
        # last admin protection
        if _current_group_role(u, m) == 'GROUP_ADMIN' and (payload.status in {'SUSPENDED','ENDED','INACTIVE'} or payload.groupRole=='MEMBER'):
            if self._admin_count(group_id) <= 1:
                raise AppError(409,'Conflict','No se puede retirar al último administrador','CONFLICT')
        if payload.groupRole == 'GROUP_ADMIN':
            if self._admin_count(group_id) >= 2 and _current_group_role(u, m) != 'GROUP_ADMIN':
                raise AppError(409,'Conflict','Grupo ya tiene dos administradores','CONFLICT')
            if global_role(u)!='GLOBAL_ADMIN': u.id_rol='R04'
        elif payload.groupRole == 'MEMBER':
            if global_role(u)!='GLOBAL_ADMIN': u.id_rol='R02'
        if payload.status:
            map_status={'ACTIVE':'activo','SUSPENDED':'inactivo','ENDED':'inactivo','INACTIVE':'inactivo'}
            m.estado=map_status.get(payload.status, payload.status.lower())
        self.db.add(u); self.db.add(m)
        self.db.add(HistoricoMembresia(id_historico=f"HM-{uuid4().hex[:12]}", codigo_usuario=u.codigo, id_grupo=group_id, id_rol=u.id_rol, fecha_ingreso=_now(), fecha_fin=None if m.estado=='activo' else _now(), estado=m.estado))
        self.db.flush()
        hist = self.db.execute(select(HistoricoMembresia).where(HistoricoMembresia.id_grupo==group_id, HistoricoMembresia.codigo_usuario==user_id).order_by(HistoricoMembresia.fecha_ingreso)).scalars().first()
        return Membership(userId=u.codigo, groupId=group_id, groupRole=_current_group_role(u, m), status=_map_membership_status(m.estado), period=m.periodo, fechaIngreso=hist.fecha_ingreso if hist else _now(), fechaFin=None)

    def membership_history(self, actor: Usuario, group_id: str, user_id: str):
        if not (actor.codigo==user_id or is_global_admin(actor) or is_readonly_staff(actor) or self._is_group_admin_for(actor, group_id)):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        rows=self.db.execute(select(HistoricoMembresia).where(HistoricoMembresia.id_grupo==group_id, HistoricoMembresia.codigo_usuario==user_id).order_by(HistoricoMembresia.fecha_ingreso)).scalars().all()
        out=[]
        for h in rows:
            out.append(MembershipHistorySegment(groupRole=_historical_group_role(h), status=_map_membership_status(h.estado), period=h.periodo if hasattr(h, 'periodo') else '-', fechaIngreso=h.fecha_ingreso, fechaFin=h.fecha_fin))
        return out
